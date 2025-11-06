import imaplib, email
from email.header import decode_header
import os
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables
load_dotenv()

EMAIL_USER = os.getenv("EMAIL_USER")
EMAIL_PASS = os.getenv("EMAIL_PASS")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

client = OpenAI(api_key=OPENAI_API_KEY)

def fetch_emails(n=5):
    mail = imaplib.IMAP4_SSL("imap.gmail.com")
    mail.login(EMAIL_USER, EMAIL_PASS)
    mail.select("inbox")

    status, data = mail.search(None, "ALL")
    mail_ids = data[0].split()[-n:]
    emails = []

    for i in mail_ids:
        status, data = mail.fetch(i, "(RFC822)")
        msg = email.message_from_bytes(data[0][1])
        subject, encoding = decode_header(msg["Subject"])[0]
        if isinstance(subject, bytes):
            subject = subject.decode(encoding or "utf-8")
        from_ = msg.get("From")
        body = ""

        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain":
                    body += part.get_payload(decode=True).decode("utf-8", errors="ignore")
        else:
            body = msg.get_payload(decode=True).decode("utf-8", errors="ignore")

        emails.append({"from": from_, "subject": subject, "body": body})
    mail.logout()
    return emails

def summarize_email(email_text):
    prompt = f"Summarize this email in 3-4 bullet points:\n\n{email_text[:3000]}"
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )
    return response.choices[0].message.content.strip()

def autonomous_email_agent():
    print("📬 Fetching recent emails...")
    emails = fetch_emails(5)
    summaries = []

    for i, mail in enumerate(emails, start=1):
        print(f"\n🔹 Email {i}: {mail['subject']} (from {mail['from']})")

        importance_prompt = f"""
        You are an AI email assistant. Determine if this email is important (1) or routine (0):
        {mail['body'][:1000]}
        """
        decision = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": importance_prompt}]
        ).choices[0].message.content.strip()

        if "1" in decision or "important" in decision.lower():
            print("🟢 Marked as important. Summarizing...")
            summary = summarize_email(mail["body"])
            summaries.append({
                "from": mail["from"],
                "subject": mail["subject"],
                "summary": summary
            })
        else:
            print("⚪ Skipped (not important).")

    with open("email_summaries.txt", "w") as f:
        for s in summaries:
            f.write(f"From: {s['from']}\nSubject: {s['subject']}\nSummary:\n{s['summary']}\n\n{'-'*50}\n")

    print("\n✅ Summary saved in email_summaries.txt")

# Run the agent
autonomous_email_agent()
