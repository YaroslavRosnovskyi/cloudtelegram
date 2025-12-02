import os
import asyncio
import logging
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from datetime import datetime

from telegram import Update, File
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from google.cloud import vision, storage, firestore
from PIL import Image
import numpy as np
from sentence_transformers import SentenceTransformer
import chromadb
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

@dataclass
class PhotoMetadata:
    """Represents metadata for a photo in the gallery."""
    file_id: str
    user_id: int
    filename: str
    upload_date: datetime
    gcs_path: str
    labels: List[str]
    text_content: str
    dominant_colors: List[str]
    objects: List[str]
    embedding: Optional[np.ndarray] = None

class PhotoSearchBot:
    """Advanced Telegram bot for photo gallery search using Google Cloud Vision API."""
    
    def __init__(self):
        self.telegram_token = os.getenv('TELEGRAM_TOKEN')
        self.gcp_project_id = os.getenv('GCP_PROJECT_ID')
        self.gcs_bucket_name = os.getenv('GCS_BUCKET_NAME')
        
        self.vision_client = vision.ImageAnnotatorClient()
        self.storage_client = storage.Client(project=self.gcp_project_id)
        self.firestore_client = firestore.Client(project=self.gcp_project_id, database='photo-analyzer-bot-db')
        
        self.sentence_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        self.chroma_client = chromadb.PersistentClient(path="./chroma_db")
        self.collection = self.chroma_client.get_or_create_collection(
            name="photo_embeddings",
            metadata={"hnsw:space": "cosine"}
        )
        
        try:
            self.application = Application.builder().token(self.telegram_token).build()
            self._setup_handlers()
        except Exception as e:
            logger.error(f"Failed to initialize Telegram bot: {e}")
            raise
    
    def _setup_handlers(self):
        """Set up Telegram bot command and message handlers."""
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("search", self.search_command))
        self.application.add_handler(CommandHandler("stats", self.stats_command))
        self.application.add_handler(MessageHandler(filters.PHOTO, self.handle_photo))
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_search_text))
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle the /start command."""
        welcome_message = """
Welcome to Advanced Photo Search Bot!

I can help you organize and search through your photo gallery using AI.

**Features:**
• Upload photos and I'll analyze them using Google Cloud Vision API
• Search for photos using natural language (e.g., "orange cat", "sunset", "birthday party")
• Find photos with specific text content
• Color-based search
• Object recognition

**Getting Started:**
1. Send me photos to build your gallery
2. Use /search <query> or just type what you're looking for
3. Use /stats to see your gallery statistics

Type /help for more commands!
        """
        await update.message.reply_text(welcome_message)
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle the /help command."""
        help_message = """
**Available Commands:**

/start - Welcome message and introduction
/help - Show this help message
/search <query> - Search your photo gallery
/stats - Show gallery statistics
        """
        await update.message.reply_text(help_message)
    
    async def handle_photo(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle incoming photos from users."""
        try:
            user_id = update.effective_user.id
            photo = update.message.photo[-1] 
            
            processing_msg = await update.message.reply_text(
                "📸 Processing your photo... This may take a moment."
            )
            
            file: File = await photo.get_file()
            photo_data_array = await file.download_as_bytearray()
            photo_data = bytes(photo_data_array)
            
            metadata = await self._analyze_photo(photo_data, photo.file_id, user_id)
            
            await self._store_photo_metadata(metadata)
            
            description = self._generate_photo_description(metadata)
            
            await processing_msg.edit_text(
                f"✅ Photo processed successfully!\n\n{description}"
            )
            
        except Exception as e:
            logger.error(f"Error processing photo: {e}")
            await update.message.reply_text(
                "❌ Sorry, I couldn't process your photo. Please try again."
            )
    
    async def _analyze_photo(self, photo_data: bytes, file_id: str, user_id: int) -> PhotoMetadata:
        """Analyze photo using Google Cloud Vision API."""
        image = vision.Image(content=photo_data)
        
        features = [
            vision.Feature(type_=vision.Feature.Type.LABEL_DETECTION, max_results=20),
            vision.Feature(type_=vision.Feature.Type.TEXT_DETECTION),
            vision.Feature(type_=vision.Feature.Type.OBJECT_LOCALIZATION, max_results=20),
            vision.Feature(type_=vision.Feature.Type.IMAGE_PROPERTIES),
        ]
        
        request = vision.AnnotateImageRequest(image=image, features=features)
        response = self.vision_client.annotate_image(request=request)
        
        labels = [label.description.lower() for label in response.label_annotations]
        
        text_content = ""
        if response.text_annotations:
            text_content = response.text_annotations[0].description.lower()
        
        objects = [obj.name.lower() for obj in response.localized_object_annotations]
        
        dominant_colors = []
        if response.image_properties_annotation and response.image_properties_annotation.dominant_colors:
            seen_colors = set()
            for color in response.image_properties_annotation.dominant_colors.colors[:8]:
                rgb = color.color
                color_name = self._rgb_to_color_name(rgb.red, rgb.green, rgb.blue)
                if color_name not in seen_colors:
                    dominant_colors.append(color_name)
                    seen_colors.add(color_name)
                if len(dominant_colors) >= 3:
                    break
        
        gcs_path = await self._upload_to_gcs(photo_data, file_id)
        
        color_emphasis = " ".join(dominant_colors * 2)
        object_emphasis = " ".join(objects * 2)
        description = f"{' '.join(labels)} {text_content} {object_emphasis} {color_emphasis} {' '.join(labels)}"
        embedding = self.sentence_model.encode(description)
        
        return PhotoMetadata(
            file_id=file_id,
            user_id=user_id,
            filename=f"{file_id}.jpg",
            upload_date=datetime.now(),
            gcs_path=gcs_path,
            labels=labels,
            text_content=text_content,
            dominant_colors=dominant_colors,
            objects=objects,
            embedding=embedding
        )
    
    async def _upload_to_gcs(self, photo_data: bytes, file_id: str) -> str:
        """Upload photo to Google Cloud Storage."""
        bucket = self.storage_client.bucket(self.gcs_bucket_name)
        blob_name = f"photos/{file_id}.jpg"
        blob = bucket.blob(blob_name)
        
        blob.upload_from_string(photo_data, content_type='image/jpeg')
        
        return blob_name
    
    async def _store_photo_metadata(self, metadata: PhotoMetadata):
        """Store photo metadata in Firestore and ChromaDB."""
        doc_ref = self.firestore_client.collection('photo_metadata').document(metadata.file_id)
        doc_ref.set({
            'user_id': metadata.user_id,
            'filename': metadata.filename,
            'upload_date': metadata.upload_date,
            'gcs_path': metadata.gcs_path,
            'labels': metadata.labels,
            'text_content': metadata.text_content,
            'dominant_colors': metadata.dominant_colors,
            'objects': metadata.objects
        })
        
        self.collection.add(
            embeddings=[metadata.embedding.tolist()],
            documents=[f"{' '.join(metadata.labels)} {metadata.text_content} {' '.join(metadata.objects * 2)} {' '.join(metadata.dominant_colors * 2)}"],
            metadatas=[{
                'file_id': metadata.file_id,
                'user_id': metadata.user_id,
                'labels': ','.join(metadata.labels),
                'colors': ','.join(metadata.dominant_colors),
                'objects': ','.join(metadata.objects)
            }],
            ids=[metadata.file_id]
        )
    
    async def search_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle the /search command."""
        if not context.args:
            await update.message.reply_text(
                "Please provide a search query. Example: /search orange cat"
            )
            return
        
        query = " ".join(context.args)
        await self._perform_search(update, query)
    
    async def handle_search_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text messages as search queries."""
        query = update.message.text
        await self._perform_search(update, query)
    
    async def _perform_search(self, update: Update, query: str):
        """Perform semantic search through the photo gallery."""
        try:
            user_id = update.effective_user.id
            
            enhanced_query = f"{query} {query}"
            query_embedding = self.sentence_model.encode(enhanced_query)
            
            results = self.collection.query(
                query_embeddings=[query_embedding.tolist()],
                n_results=5,
                where={"user_id": user_id}
            )
            
            if not results['ids'][0]:
                await update.message.reply_text(
                    "🔍 No matching photos found. Try uploading some photos first!"
                )
                return
            
            await update.message.reply_text(
                f"🔍 Found {len(results['ids'][0])} matching photos for: '{query}'"
            )
            
            for i, file_id in enumerate(results['ids'][0]):
                doc_ref = self.firestore_client.collection('photo_metadata').document(file_id)
                doc = doc_ref.get()
                
                if doc.exists:
                    data = doc.to_dict()
                    confidence = 1 - results['distances'][0][i]
                    
                    caption = f"📊 Confidence: {confidence:.1%}\n"
                    caption += f"🏷️ Labels: {', '.join(data['labels'][:5])}\n"
                    if data['text_content']:
                        caption += f"📝 Text: {data['text_content'][:100]}...\n"
                    caption += f"🎨 Colors: {', '.join(data['dominant_colors'])}"
                    
                    await update.message.reply_photo(
                        photo=file_id,
                        caption=caption
                    )
        
        except Exception as e:
            logger.error(f"Error performing search: {e}")
            await update.message.reply_text(
                "❌ Sorry, I couldn't search your photos. Please try again."
            )
    
    async def stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show gallery statistics."""
        try:
            user_id = update.effective_user.id
            
            photos_ref = self.firestore_client.collection('photo_metadata')
            query = photos_ref.where('user_id', '==', user_id)
            photos = list(query.stream())
            
            if not photos:
                await update.message.reply_text("📊 You don't have any photos in your gallery yet!")
                return
            
            total_photos = len(photos)
            all_labels = []
            all_colors = []
            
            for doc in photos:
                data = doc.to_dict()
                all_labels.extend(data.get('labels', []))
                all_colors.extend(data.get('dominant_colors', []))
            
            from collections import Counter
            top_labels = Counter(all_labels).most_common(5)
            top_colors = Counter(all_colors).most_common(3)
            
            stats_message = f"""📊 **Your Gallery Statistics**
            
📸 Total Photos: {total_photos}

🏷️ **Top Labels:**
{chr(10).join([f"• {label}: {count}" for label, count in top_labels])}

🎨 **Dominant Colors:**
{chr(10).join([f"• {color}: {count}" for color, count in top_colors])}

💡 Try searching for any of these labels or colors!
            """
            
            await update.message.reply_text(stats_message)
        
        except Exception as e:
            logger.error(f"Error generating stats: {e}")
            await update.message.reply_text("Couldn't generate statistics.")
    
    def _generate_photo_description(self, metadata: PhotoMetadata) -> str:
        """Generate a user-friendly description of the analyzed photo."""
        description = "**Analysis Results:**\n\n"
        
        if metadata.labels:
            description += f"**Labels:** {', '.join(metadata.labels[:5])}\n"
        
        if metadata.objects:
            description += f"**Objects:** {', '.join(metadata.objects[:5])}\n"
        
        if metadata.dominant_colors:
            description += f"**Colors:** {', '.join(metadata.dominant_colors)}\n"
        
        if metadata.text_content:
            text_preview = metadata.text_content[:100] + "..." if len(metadata.text_content) > 100 else metadata.text_content
            description += f"**Text Found:** {text_preview}\n"
        
        return description
    
    def _rgb_to_color_name(self, r: float, g: float, b: float) -> str:
        """Convert RGB values to color names with improved orange detection."""
        r, g, b = max(0, min(255, int(r))), max(0, min(255, int(g))), max(0, min(255, int(b)))
        
        brightness = (r + g + b) / 3
        max_val = max(r, g, b)
        min_val = min(r, g, b)
        saturation = (max_val - min_val) / max_val if max_val > 0 else 0
        
        if saturation < 0.15:
            if brightness < 40:
                return "black"
            elif brightness > 220:
                return "white"
            else:
                return "gray"
        
        
        
        if r > 150 and g > 60 and b < 100:
            if g >= r * 0.4 and g <= r * 0.8:
                if r > g + 40:
                    return "orange"
                else:
                    return "yellow"
            elif g < r * 0.6:
                return "orange"
        
        
        if r > g and r > b:
            if g > 120 and b < 80:
                if r > g + 30:
                    return "orange"
                else:
                    return "yellow"
            elif b > 120:
                return "purple"
            elif g > 80:
                if r > 180:
                    return "orange"
                else:
                    return "brown"
            else:
                return "red"
                
        elif g > r and g > b:
            if r > 100:
                if r > 140:
                    return "yellow"
                else:
                    return "green"
            elif b > 100:
                return "cyan"
            else:
                return "green"
                
        elif b > r and b > g:
            if r > 100:
                return "purple"
            elif g > 100:
                return "cyan"
            else:
                return "blue"
        
        
        if r > 70 and g > 35 and b < 70:
            if brightness < 130:
                return "brown"
        
        
        if r > 180 and g > 140 and b > 100:
            if r > g + 20 and r > b + 40:
                return "orange"
        
        
        return "gray"
    
    def run(self):
        """Start the bot."""
        logger.info("Starting Photo Search Bot...")
        self.application.run_polling()

if __name__ == "__main__":
    bot = PhotoSearchBot()
    bot.run()