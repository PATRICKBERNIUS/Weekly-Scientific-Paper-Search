import asyncio
from notebooklm import NotebookLMClient, AudioLength, AudioFormat
from config import chat_prompt, audio_prompt
from pathlib import Path
from datetime import date, datetime
from dateutil.relativedelta import relativedelta

today = date.today()
month_ago = today - relativedelta(months=1)



# notebooklm login



async def main():




    # Create client from saved authentication
    async with NotebookLMClient.from_storage() as client:
        # List notebooks
        notebooks = await client.notebooks.list()
        print(f"Found {len(notebooks)} notebooks")
        # remove notebooks older than a month
        for notebook in notebooks:
            print(notebook.created_at.date())
            if notebook.title == "Weekly Scientific Papers Update" and notebook.created_at.date() < month_ago:
                await client.notebooks.delete(notebook.id)
                
                

        # Create a new notebook
        nb = await client.notebooks.create("Weekly Scientific Papers Update")
        print(f"Created: {nb.id}")

        # Add sources

        for file in Path("data/uploads/").iterdir():
            print(f"Adding {file} to noteboook.")
            await client.sources.add_file(nb.id, file)

        
        # Ask a question
        result = await client.chat.ask(nb.id, chat_prompt)
        Path("pods/chat_summary.md").write_text(result.answer, encoding="utf-8")
        print(f"Chat summary saved to pods/chat_summary.md")

        

        #print(result.answer)

        # Generate a podcast
        status = await client.artifacts.generate_audio(
            nb.id,
            source_ids=None,
            instructions=audio_prompt,
            audio_format=AudioFormat.DEEP_DIVE,
            audio_length=AudioLength.DEFAULT,
            language="en"

            )
        await client.artifacts.wait_for_completion(nb.id, status.task_id, timeout=1200)
        output_path = await client.artifacts.download_audio(nb.id, "pods/podcast.m4a")
        print(f"Audio saved to: {output_path}")


asyncio.run(main())