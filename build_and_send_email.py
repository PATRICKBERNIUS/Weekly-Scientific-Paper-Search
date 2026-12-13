from pathlib import Path
import os
import smtplib
from email.message import EmailMessage
from dotenv import load_dotenv
import pandas as pd


load_dotenv()
GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")
REACTION_URL = os.getenv("REACTION_URL")



def build_email():

    top_papers = pd.read_parquet("data/top_papers_for_week.parquet")
    pod_path = Path("pods/podcast.m4a")
    with pod_path.open("rb") as f:
        pod_data = f.read()

    chat_path = Path("pods/chat_summary.md")
    with chat_path.open("r", encoding="utf-8") as f:
        chat_data = f.read()


    html = ""

    for row in top_papers.itertuples():
        title = row.title
        date = row.pub_date
        url = row.url
        id = row.paper_id
        like_link = f"{REACTION_URL}?paper_id={id}&reaction=Like"
        dislike_link = f"{REACTION_URL}?paper_id={id}&reaction=Dislike"
        

        #text += ("\n".join([title, date, url, like_link, dislike_link]) + "\n\n")
        html += f"""
            <p>
            <b>{title}</b><br>
            {date}<br>
            <a href="{url}">Read paper</a> |
            <a href="{like_link}">👍 Like</a> |
            <a href="{dislike_link}">👎 Dislike</a>
            </p>
            """

    message = f"""Here is your weekly scientific papers update update!:

    {html}

    """

    msg = EmailMessage()
    msg["Subject"] = "Weekly Scientific Papers Update"
    msg["From"] = GMAIL_ADDRESS
    msg["To"] = GMAIL_ADDRESS
    msg.set_content(message)
    msg.add_alternative(html, subtype="html")


    msg.add_attachment(
        pod_data,
        maintype="audio",
        subtype="mpeg",
        filename=pod_path.name
    )

    msg.add_attachment(
        chat_data,
        subtype="markdown",
        filename=chat_path.name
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
