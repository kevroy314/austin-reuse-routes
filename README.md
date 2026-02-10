# Austin On-Demand Recycling & Disposal Assistant

This Streamlit application helps users understand how to properly dispose of or recycle items using the City of Austin's on-demand service. The application uses an AI agent to provide personalized recommendations based on the items users want to dispose of.

## Features

- Real-time chat interface for item disposal queries
- Integration with Austin's Recollect API
- AI-powered recommendations
- Automatic documentation updates from Austin's website
- Docker support for easy deployment

## Prerequisites

- Python 3.11 or higher
- Docker (optional, for containerized deployment)
- OpenAI API key
- Yarn (optional, for using the provided scripts)

## Setup

1. Clone the repository
2. Create a `.streamlit/secrets.toml` file with your OpenAI API key:
   ```toml
   [openai]
   api_key = "your-api-key-here"
   ```
   Note: Make sure to add `.streamlit/secrets.toml` to your `.gitignore` file to keep your API key secure.

## Running the Application

### Using Docker (Recommended)

1. Build the Docker image:
   ```bash
   yarn build
   ```

2. Start the container:
   ```bash
   yarn start
   ```

3. Access the application at http://localhost:8501

### Running Locally

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Start the application:
   ```bash
   yarn dev
   ```

3. Access the application at http://localhost:8501

## Usage

1. Open the application in your web browser
2. Type your items in the chat input (e.g., "I need to dispose of a couch and a refrigerator")
3. The AI assistant will provide specific instructions for each item
4. Follow the provided instructions for proper disposal

## Technical Details

The application uses:
- Streamlit for the web interface
- LangChain for AI agent functionality
- OpenAI's GPT-4 for natural language understanding
- BeautifulSoup4 for web scraping
- Docker for containerization

## Security Notes

- The application uses Streamlit's secrets management system to securely handle the OpenAI API key
- Never commit the `.streamlit/secrets.toml` file to version control
- For production deployment, use your platform's secrets management system (e.g., Streamlit Cloud secrets)

## License

ISC 