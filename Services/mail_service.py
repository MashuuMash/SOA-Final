from fastapi import FastAPI, Form
from email.message import EmailMessage
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from fastapi.middleware.cors import CORSMiddleware
import base64
from fastapi.responses import JSONResponse

mail_app = FastAPI(title="Mail Service")

mail_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
SCOPES = ['https://www.googleapis.com/auth/gmail.send']

# ---------------- Gmail Setup ----------------
def send_email_gmail(to_email: str, subject: str, body: str):
    try:
        creds = None
        try:
            creds = Credentials.from_authorized_user_file("token.json", SCOPES)
        except Exception:
            creds = None

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    "information.json",
                    SCOPES
                )
                creds = flow.run_local_server(port=0)
            with open("token.json", "w") as token:
                token.write(creds.to_json())

        service = build("gmail", "v1", credentials=creds)
        message = EmailMessage()
        message.add_alternative(body, subtype='html')
        message["To"] = to_email
        message["From"] = "Pocket Trip - Your best travel partner <duykhang2005htp@gmail.com>"
        message["Subject"] = subject

        encoded_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
        service.users().messages().send(userId="me", body={"raw": encoded_message}).execute()
        print(f"Mail sent to {to_email}")
        return True

    except Exception as e:
        print("Error sending mail:", e)
        return False

# ---------------- Send Gmail ----------------
@mail_app.post("/send-mail")
def send_mail(
    to_email: str = Form(...),
    subject: str = Form(...),
    body: str = Form(...)
):

    is_successful = send_email_gmail(to_email, subject, body)
    if is_successful:
        return {"status": "success", "message": f"Mail sent to {to_email}"}
    else:
        return JSONResponse(status_code=500, content={"status": "error", "message": "Failed to send email. Check service logs for details."})
