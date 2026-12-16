chat_prompt = """
    These are this week's papers from my research digest. For each paper, give me: 
    (1) a one-sentence plain-language summary, 
    (2) the main method or approach, 
    (3) the key finding, and 
    (4) one limitation or open question. 
    Then end with a short section on any themes, overlaps, or tensions across the papers. 
    I have a background in data science and machine learning and growing interest in bioinformatics, 
    so skip basic ML explanations but briefly define specialized biology terms. I am also just curious about 
    a variety of topics and like to learn about anything interesting.

    Please also help me decide which of these papers to read in full. 
    Rank them from most to least worth my time, and for each give two or three sentences on why: 
    how novel it is, 
    how strong the evidence looks, 
    and whether the methods could be useful in my own work in data science, ML, or bioinformatics. 
    Be honest. If a paper is incremental or the evidence is thin, say so. Keep it relatively concise as 
    I mainly want the general idea and to identify if I should read some papers in full.
            """



audio_prompt = """
    This is a weekly research roundup for a listener with a data science and ML background who's curious about machine learning, computer science, bioinformatics and other intersting topics. 
    Give each paper a short segment: what problem it tackles, what they did, and why it matters. Explain the intuition behind methods rather than the math.
    The main goal is for the listener to identify papers that they would be most interested in exploring deeper. You don't have to tie all the papers together, tackle them seperately.
"""



# short description of subjects you're interested in. Example (Generative AI, Oncology, Strength Training, etc.)
QUERY = ["machine learning","deep learning","computer science","large language models","data science","bioinformatics","computational biology", "drug discovery", "cancer research", "disease prevention", "health and wellness", "quantum computing"]



fieldsOfStudy = "Computer Science,Medicine,Chemistry,Biology,Materials Science,Physics,Psychology,Business,Economics,Philosophy,Mathematics,Engineering,Environmental Science,Agricultural and Food Sciences"

