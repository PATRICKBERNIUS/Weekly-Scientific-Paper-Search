import asyncio
from notebooklm import NotebookLMClient, AudioLength, AudioFormat
import pandas as pd
from config import chat_prompt, audio_prompt
from pathlib import Path
from urllib.request import Request, urlopen



# notebooklm login



async def main():




    # Create client from saved authentication
    async with NotebookLMClient.from_storage() as client:
        # List notebooks
        notebooks = await client.notebooks.list()
        print(f"Found {len(notebooks)} notebooks")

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