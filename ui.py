import asyncio
import nest_asyncio
nest_asyncio.apply()
loop = asyncio.new_event_loop()
asyncio.set_event_loop(loop)

import streamlit as st
import pandas as pd
import datetime
import os
import json
import io

from langchain.chains import LLMChain, RetrievalQA
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_google_genai.embeddings import GoogleGenerativeAIEmbeddings
from langchain.prompts import PromptTemplate
from langchain_community.vectorstores import Chroma
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.document_loaders import DataFrameLoader
from langchain.schema import Document

# 🔑 Gemini API Key
os.environ["GOOGLE_API_KEY"] = "AIzaSyCeD2C4jbIaWUcZNEeVGjEzKN3LCLyiNb4"

st.set_page_config(page_title="AI Task Manager", layout="centered")
st.title("AI Task Manager")
st.write("""
Upload a task spreadsheet and:
- Ask questions like *"What tasks are due next week?"*
- Use plain English to *add, update, or delete tasks*
""")

uploaded_file = st.file_uploader("📁 Upload your Excel file", type=["xlsx"])

# Session state
if "df" not in st.session_state:
    st.session_state.df = None
if "qa_chain" not in st.session_state:
    st.session_state.qa_chain = None

llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0.2)

# 🔧 Prompt for task editing
prompt_template = PromptTemplate(
    input_variables=["tasks", "instruction"],
    template="""
You are an AI assistant managing a task list. The current tasks are:

{tasks}

User instruction:
"{instruction}"

Your job is to extract the user's intent and return ONLY a single-line JSON object in one of these formats:

1. Add a task:
{{"action": "add", "task": "<task name>", "due_date": "YYYY-MM-DD", "status": "Not Started" or "In Progress" or "Completed"}}

2. Update a task's status:
{{"action": "update", "task": "<existing task name>", "status": "Not Started" or "In Progress" or "Completed"}}

3. Delete a task:
{{"action": "delete", "task": "<existing task name>"}}

Rules:
- NO explanation or markdown. Return ONLY the raw JSON line.
- If the instruction is missing key information, return:
{{"action": "error", "message": "Missing or unclear instruction."}}
"""
)

# 🔍 Build RAG chain (in-memory, no persist_directory)
def setup_qa_chain(df):
    task_col = df.columns[0]

    df["Combined"] = (
        "Task: " + df[task_col].astype(str) + "\n" +
        "Due Date: " + df["Due Date"].astype(str) + "\n" +
        "Status: " + df["Status"].astype(str)
    )

    loader = DataFrameLoader(df[["Combined"]], page_content_column="Combined")
    docs = loader.load()
    docs = [Document(page_content=str(doc.page_content), metadata={}) for doc in docs]

    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    chunks = splitter.split_documents(docs)

    embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
    vectordb = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings
    )
    retriever = vectordb.as_retriever()
    return RetrievalQA.from_chain_type(llm=llm, retriever=retriever)

# 🎯 Parse task instruction into JSON
def process_instruction(instruction, df):
    task_text = df.to_string(index=False) if not df.empty else "(no tasks)"
    chain = LLMChain(llm=llm, prompt=prompt_template)
    try:
        response = chain.run(tasks=task_text, instruction=instruction).strip()
        result = json.loads(response)
        return result
    except Exception as e:
        return {"action": "error", "message": f"Failed to parse JSON: {e}"}

# 🌐 App logic
if uploaded_file:
    if st.session_state.df is None:
        st.session_state.df = pd.read_excel(uploaded_file)
        st.session_state.qa_chain = setup_qa_chain(st.session_state.df)

    df = st.session_state.df
    st.subheader("📋 Current Tasks")
    st.dataframe(df, use_container_width=True)

    # 🔍 RAG Q&A
    st.markdown("---")
    st.subheader("🔎 Ask Questions About the Tasks")
    user_question = st.text_input("e.g. What tasks are In Progress?")
    if st.button("Ask"):
        if user_question and st.session_state.qa_chain:
            result = st.session_state.qa_chain.run(user_question)
            st.success(result)

    # 🧠 Edit Tasks
    st.markdown("---")
    st.subheader("✏️ Ask to Add, Update, or Delete Tasks")
    user_edit = st.text_input("e.g. Add task to finalize report due Friday")
    if st.button("Run Instruction") and user_edit:
        result = process_instruction(user_edit, df)

        if result.get("action") == "add":
            new_row = {
                df.columns[0]: result.get("task", "Unnamed Task"),
                "Due Date": result.get("due_date", ""),
                "Status": result.get("status", "Not Started")
            }
            st.session_state.df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
            st.session_state.qa_chain = setup_qa_chain(st.session_state.df)
            st.success(f"✅ Added task: {new_row[df.columns[0]]}")

        elif result.get("action") == "update":
            task_name = result.get("task")
            if task_name in df[df.columns[0]].values:
                idx = df[df[df.columns[0]] == task_name].index[0]
                st.session_state.df.at[idx, "Status"] = result["status"]
                st.session_state.qa_chain = setup_qa_chain(st.session_state.df)
                st.success(f"✅ Updated task: {task_name}")
            else:
                st.error(f"❌ Task '{task_name}' not found.")

        elif result.get("action") == "delete":
            task_name = result.get("task")
            if task_name in df[df.columns[0]].values:
                st.session_state.df = df[df[df.columns[0]] != task_name]
                st.session_state.qa_chain = setup_qa_chain(st.session_state.df)
                st.success(f"🗑️ Deleted task: {task_name}")
            else:
                st.error(f"❌ Task '{task_name}' not found.")

        elif result.get("action") == "error":
            st.error(f"⚠️ Instruction issue: {result.get('message')}")
        else:
            st.error("⚠️ Unrecognized action.")

        st.dataframe(st.session_state.df, use_container_width=True)

        # 📤 Download updated Excel file
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine='xlsxwriter') as writer:
            st.session_state.df.to_excel(writer, index=False)
        buffer.seek(0)

        st.download_button(
            label="📥 Download Updated Excel File",
            data=buffer,
            file_name="updated_tasks.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

else:
    st.info("Please upload a .xlsx file to begin.")
