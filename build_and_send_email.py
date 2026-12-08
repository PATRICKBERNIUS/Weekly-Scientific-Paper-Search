from pathlib import Path
from semantic_api_functions import get_top_papers
import os
import smtplib
from email.message import EmailMessage
from dotenv import load_dotenv
import pandas as pd


load_dotenv()
GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")






def build_email():

    top_papers = pd.read_csv("data/top_papers_for_week.csv")
    pod_path = Path("pods/podcast.m4a")
    with pod_path.open("rb") as f:
        pod_data = f.read()


    text = ""

    for row in top_papers.itertuples():
        title = row.title
        date = row.pub_date
        url = row.url

        text += ("\n".join([title, date, url]) + "\n\n")

    message = f"""Here is your weekly scientific papers update update!:

    {text}

    """

    msg = EmailMessage()
    msg["Subject"] = "Weekly Scientific Papers Update"
    msg["From"] = GMAIL_ADDRESS
    msg["To"] = GMAIL_ADDRESS
    msg.set_content(message)


    msg.add_attachment(
        pod_data,
        maintype="audio",
        subtype="mpeg",
        filename=pod_path.name
    )

    return msg



def send_email(msg):
    #connect to server
    with smtplib.SMTP("smtp.gmail.com", 587) as con:
        con.starttls()
        con.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        con.sendmail(GMAIL_ADDRESS, GMAIL_ADDRESS, msg.as_string())



if __name__ == "__main__":
    test_msg = build_email()
    send_email(test_msg)
    print("Recent Papers email sent!")
