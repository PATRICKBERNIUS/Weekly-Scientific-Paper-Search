from narwhals import read_csv
import asyncio
from notebooklm import NotebookLMClient, AudioLength, AudioFormat
import pandas as pd
from config import chat_prompt, audio_prompt

week_papers = pd.read_csv("data/top_papers_for_week.csv")

# notebooklm login



async def main(week_papers):


    paper_urls = week_papers["url"].tolist()

    # Create client from saved authentication
    async with NotebookLMClient.from_storage(r"C:\Users\patbe\.notebooklm\profiles\default\storage_state.json") as client:
        # List notebooks
        notebooks = await client.notebooks.list()
        print(f"Found {len(notebooks)} notebooks")

        # Create a new notebook
        nb = await client.notebooks.create("Weekly Scientific Papers Update")
        print(f"Created: {nb.id}")

        # Add sources
        await client.sources.add_urls_batch(nb.id, paper_urls)
        
        # Ask a question
        result = await client.chat.ask(nb.id, chat_prompt)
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


asyncio.run(main(week_papers))