import streamlit as st
from openai import OpenAI
from datetime import datetime

st.set_page_config(page_title="Whistleblower Draft Assistant", page_icon="🛡️")
st.title("🛡️ Whistleblower Report Draft Assistant")

# Model/client
client = OpenAI(api_key=st.secrets["OPENAI_API_KEY"])  # set in .streamlit/secrets.toml

# Sidebar: incident fields
st.sidebar.header("Incident details")
org = st.sidebar.text_input("Organization/Department")
anonymity = st.sidebar.selectbox("Do you want to remain anonymous?", ["Yes", "No"])
incident_type = st.sidebar.text_input("Type of misconduct (e.g., fraud, safety, harassment)")
who = st.sidebar.text_area("Who was involved? (names, roles, departments)")
what = st.sidebar.text_area("What happened? (facts, sequence)")
when_where = st.sidebar.text_area("When and where did it occur?")
evidence = st.sidebar.text_area("Evidence available (files, emails, witnesses)")
impact = st.sidebar.text_area("Impact/risk to organization or stakeholders")
mitigation = st.sidebar.text_area("Mitigation or recommendations")
jurisdiction = st.sidebar.text_input("Jurisdiction or policy framework (optional)")
include_contact = st.sidebar.text_area("Contact info (leave blank to stay anonymous)")

# Initialize state
if "messages" not in st.session_state:
    st.session_state.messages = []

# System instruction: safe, structured drafting aligned to common whistleblower forms/policies
SYSTEM_PROMPT = f"""
You are a compliance drafting assistant. Draft a clear, neutral, and fact-focused whistleblower
report suitable for internal investigation intake, aligning to common form sections:
Reporter info (optional), Suspect(s), Witness(es), Allegations, Evidence, Impact, and Recommendations.
Respect anonymity if requested; if anonymous, omit reporter identity and include a clear anonymity note.
Use concise headings and bullet points; avoid legal conclusions; stick to reported facts and dates.

Organization: {org or "N/A"}
Anonymity: {anonymity}
Jurisdiction/Policy (if any): {jurisdiction or "N/A"}

Required sections:
- Summary (3–5 sentences)
- Parties (suspect(s), witness(es) if known)
- Allegations (what, when, where) with numbered points
- Evidence (available and needed)
- Impact/Risk
- Recommended next steps
- Anonymity/Confidentiality statement
"""

# Display history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Helper to assemble a structured user payload
def build_structured_payload(user_free_text: str = ""):
    return f"""
User input (free text): {user_free_text.strip()}

Structured details:
- Misconduct type: {incident_type or "N/A"}
- Who involved: {who or "N/A"}
- What happened: {what or "N/A"}
- When/Where: {when_where or "N/A"}
- Evidence: {evidence or "N/A"}
- Impact: {impact or "N/A"}
- Mitigation/Recommendations: {mitigation or "N/A"}
- Reporter contact: {"REDACTED (anonymous)" if (anonymity == "Yes" or not include_contact) else include_contact}
- Timestamp (UTC): {datetime.utcnow().isoformat()}Z

Instructions:
- Draft a professional intake-ready report.
- Use clear headings and numbered bullets for allegations.
- Add a checklist of missing info at the end.
"""

# Primary chat input
prompt = st.chat_input("Describe the incident or ask to revise the draft…")

# Buttons
col1, col2 = st.columns(2)
generate_clicked = col1.button("Generate Draft")
revise_clicked = col2.button("Revise Last Draft")

def stream_ai_response(messages):
    with st.chat_message("assistant"):
        stream = client.chat.completions.create(
            model=st.session_state.get("openai_model", "gpt-4o-mini"),
            messages=messages,
            stream=True,
            temperature=0.2,
        )
        response_text = st.write_stream(stream)
    st.session_state.messages.append({"role": "assistant", "content": response_text})

# Handle user input
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

# Generate draft on click or first run if empty
if generate_clicked or (len(st.session_state.messages) == 0 and (what or prompt)):
    user_payload = build_structured_payload(user_free_text=prompt or "")
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_payload},
    ]
    stream_ai_response(messages)

# Revise based on latest conversation
elif revise_clicked and st.session_state.messages:
    # Take entire chat history but enforce our system prompt at top
    history = [{"role": "system", "content": SYSTEM_PROMPT}]
    # Trim history to last ~6 turns to keep context lean
    tail = st.session_state.messages[-12:]
    history.extend(tail)
    # Add a revise instruction
    history.append({
        "role": "user",
        "content": "Revise the draft to improve clarity, ensure neutrality, and add a 'Missing information' checklist."
    })
    stream_ai_response(history)

st.caption("Note: This tool creates report drafts for review by compliance or legal teams and honors anonymity settings.")
