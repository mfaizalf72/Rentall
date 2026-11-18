from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from datetime import date
import httpx
import os
import json
from dotenv import load_dotenv
from google import genai
from google.genai import types
from knowledge import search_policies
from database import get_db, SessionLocal
from fastapi.middleware.cors import CORSMiddleware

# --- AI SETUP ---
load_dotenv()

# Only the new SQLAlchemy imports remain!
from database import get_db
from models import Item, User, Rental, Payment

from auth import get_password_hash, verify_password, create_access_token, get_current_user

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"], # The exact URL of your React app
    allow_credentials=True,
    allow_methods=["*"], # Allows all methods (GET, POST, etc.)
    allow_headers=["*"], # Allows all headers
)

# --- WEBHOOK HELPER FUNCTION ---
def send_payment_webhook(rental_id: int):
    webhook_url = "http://localhost:5678/webhook-test/9df92d11-4ba2-4273-b167-6e1757e7a101"
    payload = {"rental_id": rental_id, "event": "payment_completed"}
    httpx.post(webhook_url, json=payload)

def check_item_stock(item_name: str) -> str:
    """Checks the live database inventory for a specific rental item and returns its current availability status."""
    db = SessionLocal()
    try:
        # Use .ilike() for case-insensitive partial matching (e.g., "drill" matches "Power Drill")
        item = db.query(Item).filter(Item.name.ilike(f"%{item_name}%")).first()
        
        if not item:
            return "Item not found in inventory."
            
        if item.status == "available":
            return "Item is available for rent."
        elif item.status == "rented" or item.status == "active":
            return "Item is currently rented out."
        else:
            return f"Item is currently: {item.status}"
    finally:
        # Ensures the database connection is closed even if an error occurs
        db.close()


# --- PYDANTIC SCHEMAS ---
class ItemCreate(BaseModel):
    name: str
    category: str
    location: str
    daily_rate: float = Field(gt=0)

class UserCreate(BaseModel):
    name: str
    email: str
    password: str

class RentalCreate(BaseModel):
    item_id: int
    expected_return_date: date

class TicketRequest(BaseModel):
    rental_id: int
    customer_message: str

class TicketAnalysis(BaseModel):
    urgency: str
    category: str
    summary: str

class PolicyQuestion(BaseModel):
    customer_message: str


# --- ENDPOINTS ---

@app.get("/items")
def get_items(db: Session = Depends(get_db)):
    records = db.query(Item).all()
    return {"items": records}

@app.post("/items", status_code=201)
def create_item(
    item: ItemCreate, 
    db: Session = Depends(get_db), 
    current_user: dict = Depends(get_current_user)
):
    # Security Check
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to add inventory")

    # SQLAlchemy Insert
    new_item = Item(**item.model_dump())
    db.add(new_item)
    db.commit()
    db.refresh(new_item)
    
    return {
        "message": "Item added successfully",
        "item_id": new_item.id,
        "item_details": item.model_dump()
    }

@app.get("/items/{item_id}")
def get_item(item_id: int, db: Session = Depends(get_db)):
    # SQLAlchemy Select by ID
    record = db.query(Item).filter(Item.id == item_id).first()
    
    if record is None:
        raise HTTPException(status_code=404, detail="Item not found")
        
    return record

@app.post("/register", status_code=201)
def register(user: UserCreate, db: Session = Depends(get_db)):
    hashed_pw = get_password_hash(user.password)
    
    # SQLAlchemy Insert User
    new_user = User(name=user.name, email=user.email, password_hash=hashed_pw)
    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        return {
            "message": "User registered successfully",
            "user": {"id": new_user.id, "email": new_user.email, "role": new_user.role}
        }
    except IntegrityError:
        db.rollback() # Catch duplicate email errors safely
        raise HTTPException(status_code=400, detail="Email already registered")

@app.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    # SQLAlchemy Select User by Email
    record = db.query(User).filter(User.email == form_data.username).first()
    
    if record is None or not verify_password(form_data.password, record.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
        
    # Token Generation
    token_data = {"sub": str(record.id), "role": record.role}
    access_token = create_access_token(token_data)
    
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/rentals", status_code=201)
def create_rental(
    rental_req: RentalCreate, 
    db: Session = Depends(get_db), 
    current_user: dict = Depends(get_current_user)
):
    # Step 1: Verify Item exists
    item = db.query(Item).filter(Item.id == rental_req.item_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
        
    # Step 2: Verify Status is available
    if item.status != "available":
        raise HTTPException(status_code=400, detail="Item is not available")
        
    # Step 3: Create pending Rental
    new_rental = Rental(
        item_id=rental_req.item_id,
        user_id=int(current_user["id"]), 
        start_date=date.today(),
        expected_return_date=rental_req.expected_return_date,
        status="pending"  # Explicitly setting to pending
    )
    db.add(new_rental)
    
    # Use flush() to generate the rental ID without permanently saving yet
    db.flush()
    
    # Step 4: Calculate Cost
    days = (rental_req.expected_return_date - date.today()).days
    if days <= 0:
        days = 1
    total_cost = days * item.daily_rate
    
    # Step 5: Create pending Payment
    new_payment = Payment(
        rental_id=new_rental.id, 
        amount=total_cost, 
        status="pending"
    )
    db.add(new_payment)
    
    # Step 6: Commit transaction (safely saves both at the exact same time)
    db.commit()
    db.refresh(new_rental)
    
    # Step 7: Return
    return {
        "message": "Rental pending payment",
        "rental_id": new_rental.id,
        "total_cost": total_cost
    }

@app.post("/rentals/{rental_id}/return")
def return_item(
    rental_id: int, 
    db: Session = Depends(get_db), 
    current_user: dict = Depends(get_current_user)
):
    # Step 1: Find Rental
    rental = db.query(Rental).filter(Rental.id == rental_id).first()
    if rental is None:
        raise HTTPException(status_code=404, detail="Rental not found")
        
    # Step 2: Security Check
    if rental.user_id != int(current_user["id"]):
        raise HTTPException(status_code=403, detail="Not authorized to return this item")
        
    # Step 3: Status Check
    if rental.status == "completed":
        raise HTTPException(status_code=400, detail="Rental is already completed")
        
    # Step 4: Update Rental
    rental.status = "completed"
    rental.actual_return_date = date.today()
    
    # Step 5: Update Item
    item = db.query(Item).filter(Item.id == rental.item_id).first()
    if item is not None:
        item.status = "available"
        
    # Step 6: Commit
    db.commit()
    
    # Step 7: Response
    return {"message": "Item returned successfully"}

@app.post("/payments/{payment_id}/complete", status_code=200)
def complete_payment(
    payment_id: int, 
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db), 
    current_user: dict = Depends(get_current_user)
):
    # Step 1: Find Payment
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment not found")
        
    # Step 2: Idempotency Check
    if payment.status == "completed":
        raise HTTPException(status_code=400, detail="Payment already completed")
        
    # Step 3: Security/Ownership Check
    rental = db.query(Rental).filter(Rental.id == payment.rental_id).first()
    if rental.user_id != int(current_user["id"]) and current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")
        
    # Step 4: Update Payment
    payment.status = "completed"
    payment.transaction_id = "simulated_txn_99999"
    
    # Step 5: Update Rental
    rental.status = "active"
    
    # Step 6: Update Item
    item = db.query(Item).filter(Item.id == rental.item_id).first()
    if item is not None:
        item.status = "rented"
        
    # Step 7: Commit
    db.commit()
    
    # Step 8: Trigger Webhook in Background
    background_tasks.add_task(send_payment_webhook, rental.id)
    
    # Response
    return {
        "message": "Payment successful, rental activated",
        "rental_id": rental.id
    }

@app.post("/support-ticket")
def create_support_ticket(ticket: TicketRequest):
    # 1. Initialize the new SDK client 
    client = genai.Client()
    
    # 2. Create the prompt string
    prompt = f"Analyze this rental support ticket: {ticket.customer_message}"
    
    # 3. Call the API, forcing it to output data matching our TicketAnalysis schema
    response = client.models.generate_content(
        model='gemini-3.8-flash', # <--- Update this string
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=TicketAnalysis,
        )
    )
    
    # 4. Parse the structured JSON response and return it to the customer
    return {
        "rental_id": ticket.rental_id,
        "analysis": json.loads(response.text)
    }

@app.post("/ask-policy")
def ask_policy(question: PolicyQuestion):
    # 1. Search the knowledge base for relevant context
    retrieved_policy_text = search_policies(question.customer_message)
    
    # 2. Build the RAG Prompt
    prompt = f"""
    You are a helpful customer support agent for Rentall.
    Answer the customer's question using ONLY the following policy context.
    If the context does not answer the question, say "I need to transfer you to a human agent."
    
    Context: {retrieved_policy_text}
    
    Customer Question: {question.customer_message}
    """
    
    # 3. Initialize the AI client and generate a standard text response
    client = genai.Client()
    response = client.models.generate_content(
        model='gemini-3.8-flash',
        contents=prompt
    )
    
    # 4. Return the AI's reply
    return {
        "customer_message": question.customer_message,
        "ai_reply": response.text
    }

@app.post("/check-stock")
def check_stock(question: PolicyQuestion):
    # 1. Initialize the Client
    client = genai.Client()
    
    # 2. Create a chat session equipped with your Python function
    chat = client.chats.create(
        model='gemini-3.8-flash',
        config=types.GenerateContentConfig(
            tools=[check_item_stock], # Pass the actual function reference!
            temperature=0.0
        )
    )
    
    # 3. Send the user's message to the chat
    # The SDK automatically handles the back-and-forth function execution behind the scenes
    response = chat.send_message(question.customer_message)
    
    # 4. Return the AI's natural language reply
    return {
        "customer_message": question.customer_message,
        "ai_reply": response.text
    }

@app.post("/agent-chat")
def agent_chat(question: PolicyQuestion):
    # 1. Initialize the Client
    client = genai.Client()
    
    # 2. Create the multi-tool chat session
    chat = client.chats.create(
        model='gemini-3.8-flash',
        config=types.GenerateContentConfig(
            tools=[check_item_stock, search_policies],
            system_instruction="You are the Rentall virtual assistant. Use your tools to check inventory and policies to help the user. If you don't know an answer, say so.",
            temperature=0.0
        )
    )
    
    # 3. Send the user's message
    # The SDK will autonomously decide which tool to call (or if it needs to call both sequentially!)
    # Inside your agent_chat function:
    try:
        response = chat.send_message(question.customer_message)
        ai_text = response.text
    except Exception as e:
        # If Gemini crashes, times out, or returns a 503, we catch it here.
        print(f"LLM Error: {e}")
        ai_text = "I'm sorry, our AI system is currently experiencing high network demand. Please try asking your question again in a few moments."

    return {
        "customer_message": question.customer_message,
        "ai_reply": ai_text
    }
    
    