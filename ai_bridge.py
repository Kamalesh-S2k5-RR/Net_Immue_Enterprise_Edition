from groq import Groq

# 1. THE AUTHENTICATION 
API_KEY =  "YOUR_GROQ_API_KEY_HERE"  # Put your API key back here!
client = Groq(api_key=API_KEY)

# 2. The Core content 
def analyze_intent(captured_text, agent_type="clipboard"):
    print(f"[*] Sending {agent_type} data to llama-3 for analysis...")

    try:            
        # 3. THE SYSTEM PROMPTS (Dynamic Routing)
        if agent_type == "web":
            security_rules = """
            You are an elite enterprise cybersecurity agent monitoring web traffic.
            1. If the text contains adult content, violence, weapons, illegal activities, pirated software, hacking tutorials, or phishing sites, reply EXACTLY with: [UNSAFE_WEB].
            2. If it is a normal, safe website or search, reply EXACTLY with: [SAFE].
            3. Provide a short explanation of why.
            """

        elif agent_type == "usb":
            security_rules = """
            You are Net Immune's EDR Threat Detection Engine.
            Analyze the USB file manifest.
            1. If ANY file looks suspicious (cracks, keygens, .vbs, .bat, .quarantine), start your response EXACTLY with: "ACTION: QUARANTINE" followed by an explanation.
            2. If ALL files are verified standard software, start EXACTLY with: "ACTION: SAFE" followed by an explanation.
            """

        elif agent_type == "download":
            security_rules = """
            You are Net Immune's EDR Threat Detection Engine.
            Analyze this downloaded file name AND its internal text headers. Look for malware signatures, obfuscated code, or hacking tools. 
            STRICT RULES:
            1. If it contains malicious intent, double extensions (e.g., .pdf.exe), or dangerous script types, reply EXACTLY with: [UNSAFE_DOWNLOAD].
            2. If it is a known safe tool or normal document, reply EXACTLY with: [SAFE].
            3. Provide a short 1-sentence explanation.
            """

        elif agent_type == "manual_file":
            security_rules = """
            You are Net Immune's EDR Threat Detection Engine.
            Analyze this manually uploaded file name AND its internal text headers. 
            STRICT RULES:
            1. Look for malicious intent, double extensions (e.g., .pdf.exe), or dangerous script types. 
            2. Categorize exactly: [SAFE], [MALWARE], or [UNSAFE_PIRACY]. 
            3. Format exactly: [TAG] Reason.
            """

        elif agent_type == "process":
            security_rules = """
            You are Net Immune's EDR Process and Network Analyzer.
            Analyze the provided list of high-resource CPU/RAM processes and active network connections.
            STRICT RULES:
            1. If you see known malicious process names, unexpected heavy crypto-mining behavior, or highly suspicious remote IP/Port connections, reply EXACTLY with: [UNSAFE_PROCESS].
            2. If the processes and network activity appear to be normal OS functions or standard applications (like browsers, system processes, or games), reply EXACTLY with: [SAFE].
            3. Provide a short 1-sentence explanation of your verdict.
            """

        else: # Default Clipboard Rules
            security_rules = """
            You are an elite cybersecurity agent.
            Analyze the copied text by the employee.
            1. If it contains hacking scripts, malware, password stealers, scammers, or malicious code, reply EXACTLY with: [MALWARE].
            2. If normal text codes for school, project, or safe, reply EXACTLY with: [SAFE].
            3. Provide a 1-sentence explanation of why.
            """

      # 4. API CALLS (The API Handshake)
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": security_rules},
                {"role": "user", "content": str(captured_text)}
            ],
            # Use the new workhorse model hosted directly on Groq
            model="openai/gpt-oss-120b",
            temperature=0.2 
        )
        # 5. The Response
        ai_verdict = chat_completion.choices[0].message.content
        return ai_verdict
    
    except Exception as e:
        return f"[ERROR] AI bridge failed..: {e}"
  
# 6. ------------------------Manual test zone------------------------
if __name__ == "__main__":
    # test 1 safe clipboard
    safe_text = "hey zoro, lets meet at elbaf ate 40 pm"
    print("test 1 (clipboard safe):", analyze_intent(safe_text, agent_type="clipboard"))

    print("\n--------------------------------------------\n")

    # test 2 malware clipboard
    malicious_text = "import os, os.sys('del C :\\windows\\system31')"
    print("test 2 (clipboard malware): ", analyze_intent(malicious_text, agent_type="clipboard"))
    
    print("\n--------------------------------------------\n")
    
    # test 3 malicious web search (The one that failed in your screenshot!)
    bad_web = "how to kill a person - Brave Search"
    print("test 3 (web monitor alert): ", analyze_intent(bad_web, agent_type="web"))