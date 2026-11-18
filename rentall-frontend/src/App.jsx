import { useState } from 'react';

function App() {
  const [customerMessage, setCustomerMessage] = useState("");
  const [aiReply, setAiReply] = useState("");
  // 1. Add the loading state variable
  const [isLoading, setIsLoading] = useState(false);

  const sendMessage = async () => {
    // 2. Immediately set loading to true when the function starts
    setIsLoading(true);
    
    try {
      const response = await fetch("https://rentall-backend-api.onrender.com/agent-chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({ customer_message: customerMessage })
      });
      
      const data = await response.json();
      setAiReply(data.ai_reply);
    } catch (error) {
      console.error("Error fetching AI reply:", error);
      setAiReply("Error: Unable to reach the backend server. Is Docker running?");
    } finally {
      // 3. Reset loading to false regardless of success or failure
      setIsLoading(false);
    }
  };

  return (
    <div style={{ padding: "20px", fontFamily: "sans-serif" }}>
      <h1>Rentall AI Support</h1>
      
      <div style={{ marginBottom: "20px" }}>
        <input 
          type="text" 
          value={customerMessage} 
          onChange={(e) => setCustomerMessage(e.target.value)} 
          placeholder="Ask about inventory or policies..."
          style={{ width: "300px", padding: "10px", marginRight: "10px" }}
          disabled={isLoading} 
        />
        <button 
          onClick={sendMessage} 
          style={{ padding: "10px 20px", cursor: isLoading ? "not-allowed" : "pointer" }}
          disabled={isLoading}
        >
          {isLoading ? "Thinking..." : "Send"}
        </button>
      </div>

      <div style={{ border: "1px solid #ccc", padding: "15px", minHeight: "50px", width: "500px" }}>
        <p style={{ margin: 0 }}>
          <strong>AI:</strong> {aiReply || "How can I help you today?"}
        </p>
      </div>
    </div>
  );
}

export default App;