import os
from supabase import create_client, Client  # type: ignore
from dotenv import load_dotenv  # type: ignore

class Uploader:
    def __init__(self):
        load_dotenv()
        url = os.environ.get("SUPABASE_URL")
        key = os.environ.get("SUPABASE_KEY")
        if url and key:
            self.supabase: Client = create_client(url, key)
            self.configured = True
        else:
            print("Supabase credentials not found. Uploads will be disabled.")
            self.configured = False

    def upload_file(self, filepath, bucket_name, filename):
        if not self.configured:
            print(f"Skipping upload for {filename} (not configured)")
            return

        print(f"Uploading {filename} to {bucket_name}...")
        try:
            with open(filepath, 'rb') as f:
                res = self.supabase.storage.from_(bucket_name).upload(
                    file=filepath,
                    path=filename,
                    file_options={"content-type": "video/mp4" if filename.endswith(".mp4") else "image/jpeg"}
                )
                print(f"Upload successful: {filename}")
        except Exception as e:
            print(f"Upload failed: {e}")

    def get_public_url(self, bucket_name, filename):
        if not self.configured:
            return None
        
        try:
            return self.supabase.storage.from_(bucket_name).get_public_url(filename)
        except Exception as e:
            print(f"Failed to generate public URL: {e}")
            return None
