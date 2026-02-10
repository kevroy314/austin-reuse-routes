import streamlit as st
import requests
from bs4 import BeautifulSoup
import json
from langchain_openai import ChatOpenAI
from langchain.agents import AgentExecutor, create_openai_functions_agent
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.tools import Tool
from langchain.schema import SystemMessage, HumanMessage, AIMessage
import os
import time
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize session state
if 'messages' not in st.session_state:
    st.session_state.messages = []
    logger.info("Initialized messages session state")
if 'base_documentation' not in st.session_state:
    st.session_state.base_documentation = None
    logger.info("Initialized base_documentation session state")
if 'agent_executor' not in st.session_state:
    st.session_state.agent_executor = None
    logger.info("Initialized agent_executor session state")

# Check for OpenAI API key
if 'openai' not in st.secrets:
    st.error("OpenAI API key not found in Streamlit secrets. Please add it to .streamlit/secrets.toml")
    logger.error("OpenAI API key not found in secrets")
    st.stop()
else:
    logger.info("OpenAI API key found in secrets")

# Set OpenAI API key from secrets
os.environ["OPENAI_API_KEY"] = st.secrets["openai"]["api_key"]
logger.info("Set OpenAI API key from secrets")

def fetch_base_documentation():
    """Fetch the base documentation from Austin's website."""
    logger.info("Fetching base documentation from Austin's website")
    try:
        response = requests.get('https://www.austintexas.gov/ondemand')
        logger.info(f"Documentation fetch response status: {response.status_code}")
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Try different selectors to find the main content
        content = None
        selectors = [
            'main',
            'article',
            '.content',
            '#content',
            '.main-content',
            '#main-content'
        ]
        
        for selector in selectors:
            content = soup.select_one(selector)
            if content:
                break
                
        if content:
            # Get all text content, including headers and paragraphs
            doc_text = ""
            for element in content.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p', 'li']):
                doc_text += element.get_text(strip=True) + "\n"
            
            logger.info(f"Successfully fetched documentation, length: {len(doc_text)}")
            return doc_text
            
        logger.warning("No content found with any selector")
        return "Unable to fetch documentation"
    except Exception as e:
        logger.error(f"Error fetching documentation: {str(e)}")
        return f"Error fetching documentation: {str(e)}"

def search_item(search_term):
    """Search for an item using the Recollect API."""
    logger.info(f"Searching for item: {search_term}")
    url = f"https://api.recollect.net/api/areas/Austin/services/323/pages"
    params = {
        'suggest': search_term,
        'type': 'material',
        'set': 'default',
        'locale': 'en-US',
        'accept_list': 'true',
        '_': int(time.time() * 1000)
    }
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:131.0) Gecko/20100101 Firefox/131.0'
    }
    
    try:
        logger.info(f"Making API request with params: {params}")
        response = requests.get(url, params=params, headers=headers)
        logger.info(f"Search API response status: {response.status_code}")
        data = response.json()
        logger.info(f"Search API response data: {json.dumps(data, indent=2)}")
        if data and len(data) > 0:
            item_id = data[0].get('id')
            logger.info(f"Found item ID: {item_id}")
            return item_id
        logger.warning("No items found in search response")
        return None
    except Exception as e:
        logger.error(f"Error searching for item: {str(e)}")
        st.error(f"Error searching for item: {str(e)}")
        return None

def lookup_item(item_id):
    """Look up item details using the Recollect API."""
    logger.info(f"Looking up item with ID: {item_id}")
    url = f"https://api.recollect.net/api/areas/Austin/services/323/pages/en-US/{item_id}.json"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:131.0) Gecko/20100101 Firefox/131.0',
        'Accept': 'application/json, text/javascript'
    }
    
    try:
        logger.info(f"Making lookup API request to: {url}")
        response = requests.get(url, headers=headers)
        logger.info(f"Lookup API response status: {response.status_code}")
        data = response.json()
        logger.info(f"Lookup API response data: {json.dumps(data, indent=2)}")
        return data
    except Exception as e:
        logger.error(f"Error looking up item: {str(e)}")
        st.error(f"Error looking up item: {str(e)}")
        return None

def create_agent():
    """Create an agent to handle item lookups and provide recommendations."""
    logger.info("Creating new agent")
    
    # Define tools with more detailed descriptions
    tools = [
        Tool(
            name="search_item",
            func=search_item,
            description="""Search for an item using the Recollect API. 
            Input should be a search term for the item you want to dispose of.
            Returns an item ID if found, or None if not found.
            Example: search_item("couch")"""
        ),
        Tool(
            name="lookup_item",
            func=lookup_item,
            description="""Look up item details using the Recollect API.
            Input should be an item ID obtained from search_item.
            Returns detailed disposal instructions for the item.
            Example: lookup_item("12345")"""
        )
    ]
    logger.info("Tools defined")
    
    # Create the prompt template with more explicit instructions
    prompt = ChatPromptTemplate.from_messages([
        SystemMessage(content=f"""You are an expert assistant for the City of Austin's on-demand recycling and disposal service.
        Your goal is to help users understand how to properly dispose of or recycle their items.
        
        Base documentation:
        {st.session_state.base_documentation}
        
        You have access to two tools:
        1. search_item: Search for items using the Recollect API
        2. lookup_item: Get detailed information about a specific item
        
        Your task is to:
        1. Identify items mentioned in the user's input
        2. For each item:
           - Use search_item to find the item ID
           - Use lookup_item to get disposal instructions
        3. Provide clear instructions for each item
        
        Example interaction:
        User: "I need to dispose of a couch and a TV"
        Assistant: I'll help you find the disposal instructions for your items.
        
        Let me search for information about the couch first:
        [Uses search_item("couch")]
        [Uses lookup_item with the found ID]
        
        Now, let me check about the TV:
        [Uses search_item("television")]
        [Uses lookup_item with the found ID]
        
        Here are the disposal instructions for your items:
        1. For the couch: [specific instructions]
        2. For the TV: [specific instructions]
        
        Always use the tools to look up information before providing instructions.
        If you can't find an item, say so and suggest alternatives."""),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
        HumanMessage(content="{input}")
    ])
    logger.info("Prompt template created")
    
    # Create the agent with modified ChatOpenAI initialization
    llm = ChatOpenAI(
        model="gpt-3.5-turbo",
        temperature=0,
        streaming=False,
        request_timeout=30
    )
    logger.info("LLM initialized with gpt-3.5-turbo")
    agent = create_openai_functions_agent(llm, tools, prompt)
    logger.info("Agent created")
    return AgentExecutor(agent=agent, tools=tools, verbose=True)

def main():
    st.title("Austin On-Demand Recycling & Disposal Assistant")
    
    # Add debug information sidebar
    with st.sidebar:
        st.header("Debug Information")
        
        # Create a serializable version of the session state
        debug_state = {
            'messages': st.session_state.messages,
            'base_documentation': 'Loaded' if st.session_state.base_documentation else 'Not loaded',
            'agent_executor': 'Initialized' if st.session_state.agent_executor else 'Not initialized'
        }
        
        st.write("Session State:")
        st.write(json.dumps(debug_state, indent=2))
        
        # Only show environment variables that don't contain sensitive information
        safe_env = {k: v for k, v in os.environ.items() if not any(sensitive in k.lower() for sensitive in ['key', 'secret', 'password', 'token'])}
        st.write("Environment Variables:")
        st.write(json.dumps(safe_env, indent=2))
    
    # Fetch base documentation if not already done
    if st.session_state.base_documentation is None:
        with st.spinner("Loading documentation..."):
            st.session_state.base_documentation = fetch_base_documentation()
            logger.info("Base documentation loaded")
    
    # Initialize agent if not already done
    if st.session_state.agent_executor is None:
        with st.spinner("Initializing agent..."):
            st.session_state.agent_executor = create_agent()
            logger.info("Agent initialized and stored in session state")
    
    # Display chat messages
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    
    # Chat input
    if prompt := st.chat_input("What items would you like to dispose of or recycle?"):
        logger.info(f"Received user input: {prompt}")
        
        # Debug session state before adding message
        logger.info("Session state before adding message:")
        logger.info(f"Messages: {json.dumps(st.session_state.messages, indent=2)}")
        
        # Add user message to chat history
        user_message = {"role": "user", "content": prompt}
        st.session_state.messages.append(user_message)
        logger.info(f"Added user message to session state: {json.dumps(user_message)}")
        
        # Debug session state after adding message
        logger.info("Session state after adding message:")
        logger.info(f"Messages: {json.dumps(st.session_state.messages, indent=2)}")
        
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Create and run agent
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                logger.info("Using existing agent executor")
                
                # Format the input for the agent
                formatted_input = f"Please help me dispose of or recycle the following items: {prompt}"
                logger.info(f"Formatted input for agent: {formatted_input}")
                
                # Debug the agent's input processing
                logger.info("Agent input details:")
                logger.info(f"Input type: {type(formatted_input)}")
                logger.info(f"Input length: {len(formatted_input)}")
                logger.info(f"Input content: {formatted_input}")
                
                # Create the input dictionary
                agent_input = {"input": formatted_input}
                logger.info(f"Agent input dictionary: {json.dumps(agent_input, indent=2)}")
                
                # Debug the agent executor
                logger.info("Agent executor details:")
                logger.info(f"Agent executor type: {type(st.session_state.agent_executor)}")
                logger.info(f"Agent executor attributes: {dir(st.session_state.agent_executor)}")
                
                try:
                    response = st.session_state.agent_executor.invoke(agent_input)
                    logger.info(f"Agent response: {json.dumps(response, indent=2)}")
                except Exception as e:
                    logger.error(f"Error during agent invocation: {str(e)}")
                    st.error(f"Error processing your request: {str(e)}")
                    return
                
                # Add assistant message to chat history
                assistant_message = {"role": "assistant", "content": response["output"]}
                st.session_state.messages.append(assistant_message)
                logger.info(f"Added assistant message to session state: {json.dumps(assistant_message)}")
                
                # Debug final session state
                logger.info("Final session state:")
                logger.info(f"Messages: {json.dumps(st.session_state.messages, indent=2)}")
                
                st.markdown(response["output"])

if __name__ == "__main__":
    logger.info("Starting application")
    main() 