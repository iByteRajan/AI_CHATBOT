# Third-party imports
from openai import OpenAI
from decouple import config

from fastapi import FastAPI, Form, Depends
from decouple import config
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

# Internal imports
from models import Conversation, SessionLocal
from utils import send_message, logger
from utils import ask_perplexity

app = FastAPI()
# Set up the OpenAI API client
whatsapp_number = config("TO_NUMBER")
twilio_number= config("TWILIO_NUMBER")
# Dependency
def get_db():
    try:
        db = SessionLocal()
        yield db
    finally:
        db.close()

@app.post("/message")
async def reply(
    Body: str = Form(...),
    From: str = Form(...),
    db: Session = Depends(get_db),
):
    # Generate response using Perplexity
    chat_response = ask_perplexity(Body)

    from_number = From.replace("whatsapp:", "")

    # Store conversation
    try:
        conversation = Conversation(
            sender=from_number,
            message=Body,
            response=chat_response,
        )
        db.add(conversation)
        db.commit()
        logger.info(f"RAW From: {From}")
        logger.info(f"CLEAN To: {from_number}")
        logger.info(f"TWILIO From: {twilio_number}")

        logger.info(f"Conversation #{conversation.id} stored in database")
    except SQLAlchemyError as e:
        db.rollback()
        logger.error(f"DB error: {e}")

    # Send reply back to same user
    send_message(from_number, chat_response)
    return ""
