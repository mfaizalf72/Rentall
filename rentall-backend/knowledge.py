# 1. The Policy Dictionary
policies_db = {
    "late": "Items returned after the expected return date will incur a late fee of Rupees 10 per day plus the standard daily rental rate.",
    "damage": "If an item is returned damaged, the customer is responsible for the full repair or replacement cost.",
    "refund": "Cancellations made at least 24 hours prior to the rental start date are eligible for a full refund."
}

# 2. The Retrieval Function
def search_policies(user_query: str) -> str:
    query_lower = user_query.lower()
    
    # Basic string matching
    if "late" in query_lower:
        return policies_db["late"]
    elif "damage" in query_lower or "broken" in query_lower:
        return policies_db["damage"]
    elif "refund" in query_lower or "cancel" in query_lower:
        return policies_db["refund"]
        
    # Default fallback
    return "No relevant policy found"

# 3. Test Execution
if __name__ == "__main__":
    print(search_policies("I am going to be late returning the drill"))