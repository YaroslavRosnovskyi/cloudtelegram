import os
import shutil
from google.cloud import firestore, storage
from dotenv import load_dotenv
import chromadb

load_dotenv()

class DatabaseCleanup:
    """Utility to clean up all bot data from databases and storage."""
    
    def __init__(self):
        self.gcp_project_id = os.getenv('GCP_PROJECT_ID')
        self.gcs_bucket_name = os.getenv('GCS_BUCKET_NAME')
        
        self.firestore_client = firestore.Client(
            project=self.gcp_project_id, 
            database='photo-analyzer-bot-db'
        )
        self.storage_client = storage.Client(project=self.gcp_project_id)
        
    def clear_firestore(self):
        """Delete all documents from Firestore photo_metadata collection."""
        print("🗑️ Clearing Firestore database...")
        
        # Get all documents in photo_metadata collection
        docs = self.firestore_client.collection('photo_metadata').stream()
        
        deleted_count = 0
        for doc in docs:
            doc.reference.delete()
            deleted_count += 1
            
        print(f"✅ Deleted {deleted_count} documents from Firestore")
        
    def clear_cloud_storage(self):
        """Delete all photos from Google Cloud Storage."""
        print("🗑️ Clearing Cloud Storage...")
        
        bucket = self.storage_client.bucket(self.gcs_bucket_name)
        blobs = bucket.list_blobs(prefix='photos/')
        
        deleted_count = 0
        for blob in blobs:
            blob.delete()
            deleted_count += 1
            
        print(f"✅ Deleted {deleted_count} photos from Cloud Storage")
        
    def clear_chromadb(self):
        """Delete ChromaDB collection."""
        print("🗑️ Clearing ChromaDB...")
        
        try:
            chroma_client = chromadb.PersistentClient(path="./chroma_db")
            chroma_client.delete_collection(name="photo_embeddings")
            print("✅ Deleted ChromaDB collection")
        except Exception as e:
            print(f"⚠️ ChromaDB collection might not exist: {e}")
            
    def clear_local_chromadb_files(self):
        """Delete local ChromaDB files."""
        print("🗑️ Clearing local ChromaDB files...")
        
        if os.path.exists("./chroma_db"):
            shutil.rmtree("./chroma_db")
            print("✅ Deleted local ChromaDB directory")
        else:
            print("ℹ️ No local ChromaDB directory found")
            
    def cleanup_all(self):
        """Clear all bot data from all databases."""
        print("🚨 Starting complete database cleanup...")
        print("This will delete ALL photos and metadata!")
        
        confirm = input("Are you sure? Type 'DELETE ALL' to confirm: ")
        if confirm != "DELETE ALL":
            print("❌ Cleanup cancelled")
            return
            
        try:
            self.clear_firestore()
            self.clear_cloud_storage()
            self.clear_chromadb()
            self.clear_local_chromadb_files()
            
            print("\n🎉 Complete cleanup finished!")
            print("Your bot database is now empty and ready for fresh photos.")
            
        except Exception as e:
            print(f"❌ Error during cleanup: {e}")

if __name__ == "__main__":
    cleanup = DatabaseCleanup()
    
    print("Database Cleanup Options:")
    print("1. Clear everything (Firestore + Storage + ChromaDB)")
    print("2. Clear only Firestore metadata")
    print("3. Clear only Cloud Storage photos")
    print("4. Clear only ChromaDB embeddings")
    print("5. Clear only local ChromaDB files")
    
    choice = input("\nEnter your choice (1-5): ")
    
    if choice == "1":
        cleanup.cleanup_all()
    elif choice == "2":
        cleanup.clear_firestore()
    elif choice == "3":
        cleanup.clear_cloud_storage()
    elif choice == "4":
        cleanup.clear_chromadb()
    elif choice == "5":
        cleanup.clear_local_chromadb_files()
    else:
        print("❌ Invalid choice")