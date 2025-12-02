# Photo Search Telegram Bot

An advanced Telegram bot that uses Google Cloud Vision API to analyze and search through your photo gallery using natural language queries.

## Features

🤖 **AI-Powered Photo Analysis**
- Automatic image labeling and object detection
- Text extraction from images (OCR)
- Dominant color analysis
- Semantic search using natural language

🔍 **Advanced Search Capabilities**
- Search by objects: "find photos with cats"
- Search by text content: "photos with birthday text"
- Search by colors: "blue sky photos"
- Semantic search: "sunset beach vacation"

☁️ **Google Cloud Integration**
- Vision API for image analysis
- Cloud Storage for photo backup
- Firestore for metadata storage
- ChromaDB for vector similarity search

## Prerequisites

Before running this bot, you need:

1. **Telegram Bot Token**
   - Create a bot via [@BotFather](https://t.me/botfather)
   - Get your bot token

2. **Google Cloud Project**
   - Enable Vision API, Cloud Storage, and Firestore
   - Create a service account and download the JSON key
   - Create a Cloud Storage bucket for photos

## Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/photo-search-bot.git
   cd photo-search-bot
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` with your credentials:
   ```
   TELEGRAM_TOKEN=your_telegram_bot_token_here
   GCP_PROJECT_ID=your-gcp-project-id
   GCS_BUCKET_NAME=your-photos-bucket-name
   GOOGLE_APPLICATION_CREDENTIALS=path/to/your/service-account-key.json
   ```

4. **Initialize the database**
   The bot will automatically create the necessary Firestore collections and ChromaDB indices on first run.

## Usage

### Starting the Bot

```bash
python main.py
```

### Telegram Commands

- `/start` - Welcome message and introduction
- `/help` - Show available commands and search examples
- `/search <query>` - Search your photo gallery
- `/stats` - Show your gallery statistics

### Search Examples

- `"orange cat"` - Find photos with orange cats
- `"text:birthday"` - Find photos containing the word "birthday"
- `"color:blue"` - Find photos with dominant blue colors
- `"sunset beach"` - Find sunset photos at the beach
- `"people smiling"` - Find photos with happy people

## Project Structure

```
photo-search-bot/
├── main.py              # Main bot application
├── config.py            # Configuration settings
├── utils.py             # Utility functions
├── requirements.txt     # Python dependencies
├── .env.example         # Environment variables template
├── .env                 # Your environment variables (create this)
├── README.md           # This file
├── chroma_db/          # ChromaDB vector database (auto-created)
└── .github/
    └── copilot-instructions.md
```

## Google Cloud Setup

### 1. Enable APIs
```bash
gcloud services enable vision.googleapis.com
gcloud services enable storage.googleapis.com  
gcloud services enable firestore.googleapis.com
```

### 2. Create Service Account
```bash
gcloud iam service-accounts create photo-bot-service \
    --display-name="Photo Bot Service Account"

gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
    --member="serviceAccount:photo-bot-service@YOUR_PROJECT_ID.iam.gserviceaccount.com" \
    --role="roles/storage.admin"

gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
    --member="serviceAccount:photo-bot-service@YOUR_PROJECT_ID.iam.gserviceaccount.com" \
    --role="roles/datastore.user"

gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
    --member="serviceAccount:photo-bot-service@YOUR_PROJECT_ID.iam.gserviceaccount.com" \
    --role="roles/cloudvision.admin"
```

### 3. Create and Download Key
```bash
gcloud iam service-accounts keys create photo-bot-key.json \
    --iam-account=photo-bot-service@YOUR_PROJECT_ID.iam.gserviceaccount.com
```

### 4. Create Storage Bucket
```bash
gsutil mb gs://your-photos-bucket-name
```

## Deployment Options

### Local Development
Simply run `python main.py` after setting up the environment.

### Cloud Run (Recommended for production)
1. Build the Docker image:
   ```bash
   docker build -t gcr.io/YOUR_PROJECT_ID/photo-search-bot .
   ```

2. Deploy to Cloud Run:
   ```bash
   gcloud run deploy photo-search-bot \
       --image gcr.io/YOUR_PROJECT_ID/photo-search-bot \
       --platform managed \
       --region us-central1 \
       --allow-unauthenticated
   ```

## Architecture

The bot uses a multi-layered approach for photo search:

1. **Image Analysis**: Google Cloud Vision API extracts labels, objects, text, and colors
2. **Embedding Generation**: Sentence transformers create semantic embeddings
3. **Vector Storage**: ChromaDB stores embeddings for similarity search
4. **Metadata Storage**: Firestore stores structured metadata
5. **File Storage**: Google Cloud Storage for original photos

## Performance Considerations

- Images are automatically resized to optimize processing speed
- Vector search uses HNSW index for fast similarity matching
- Metadata is cached in Firestore for quick attribute filtering
- Background processing prevents blocking the Telegram bot

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

If you encounter any issues:
1. Check the logs for error messages
2. Verify your Google Cloud credentials and permissions
3. Ensure all environment variables are set correctly
4. Open an issue on GitHub with details

## Roadmap

- [ ] Face recognition and search
- [ ] Advanced filters (date, location, file size)
- [ ] Batch photo upload via ZIP files
- [ ] Photo editing capabilities
- [ ] Integration with Google Photos
- [ ] Multi-language support