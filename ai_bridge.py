from groq import Groq

# 1. THE AUTHENTICATION 
API_KEY =   #"YOUR_GROQ_API_KEY_HERE"  # Use environment variabl
client = Groq(api_key = API_KEY)

# 2. The Core content 
def analyze_intent(captured_text):
    print(f"[*] sending data to llama-3 for analysis...")

    try:            # 3. the system prompt
                    # this is the your ai strict rules
        security_rules = """
        You are a elite cybersecurity agent.
        analyze the copied text by the employee.
        if it contains a hacking scripts, malware, password stealersa, scamers or malicious code reply exactly with : [MALWARE].
        if normal text codes for school,project or safe replay exacctly with : [safe].
        provide a sentence explain of why.
        """

        # 4.API CALLS(the api handshake)
        chat_completion = client.chat.completions.create(
            messages = [
                {"role": "system", "content": security_rules},
                {"role": "user", "content": captured_text}
            ],
            model = "llama-3.1-8b-instant",
            temperature = 1.0
        )       #we use rhe fast and light weight model for instant reply
                # low temperature meand strict robotic and not reative contents
        
        # 5. The Response

        ai_verdict = chat_completion.choices[0].message.content
        return ai_verdict
    
    except Exception as e:
        return f"[ERROR] AI bridge failed..: {e}"
"""  
    # 6. ------------------------Manual test zone------------------------
if __name__ == "__main__":
    # test 1 safe
    safe_text = "hey zoro, lets meet at elbaf ate 40 pm "
    print("test 1(safe):", analyze_intent(safe_text))

    print("\n--------------------------------------------\n")

    # test 2 malware
    malicious_text = "import os, os.sys('del C :\\windows\\system31')"
    print("test 2 (malware): ", analyze_intent(malicious_text))
"""