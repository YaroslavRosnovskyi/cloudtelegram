"""
Utility functions for the Photo Search Bot.
"""
import io
import hashlib
from typing import Tuple, Dict, Any
from PIL import Image
import numpy as np

def resize_image(image_data: bytes, max_size: Tuple[int, int] = (1024, 1024)) -> bytes:
    """Resize image while maintaining aspect ratio."""
    image = Image.open(io.BytesIO(image_data))
    
    if image.mode not in ('RGB', 'L'):
        image = image.convert('RGB')
    
    image.thumbnail(max_size, Image.Resampling.LANCZOS)
    
    output = io.BytesIO()
    image.save(output, format='JPEG', quality=85)
    return output.getvalue()

def get_image_hash(image_data: bytes) -> str:
    """Generate a hash for duplicate detection."""
    return hashlib.md5(image_data).hexdigest()

def extract_dominant_colors(image_data: bytes, num_colors: int = 3) -> list:
    """Extract dominant colors from an image."""
    image = Image.open(io.BytesIO(image_data))
    image = image.convert('RGB')
    
    image.thumbnail((150, 150))
    
    np_image = np.array(image)
    pixels = np_image.reshape(-1, 3)
    
    from sklearn.cluster import KMeans
    
    kmeans = KMeans(n_clusters=num_colors, random_state=42, n_init=10)
    kmeans.fit(pixels)
    
    colors = kmeans.cluster_centers_.astype(int)
    return [rgb_to_color_name(color[0], color[1], color[2]) for color in colors]

def rgb_to_color_name(r: int, g: int, b: int) -> str:
    """Convert RGB values to human-readable color names."""
    color_map = {
        'red': (255, 0, 0),
        'green': (0, 255, 0),
        'blue': (0, 0, 255),
        'yellow': (255, 255, 0),
        'orange': (255, 165, 0),
        'purple': (128, 0, 128),
        'pink': (255, 192, 203),
        'brown': (165, 42, 42),
        'black': (0, 0, 0),
        'white': (255, 255, 255),
        'gray': (128, 128, 128),
        'cyan': (0, 255, 255),
        'magenta': (255, 0, 255),
        'lime': (0, 255, 0),
        'navy': (0, 0, 128),
        'maroon': (128, 0, 0),
        'olive': (128, 128, 0),
        'teal': (0, 128, 128),
        'silver': (192, 192, 192),
    }
    
    min_distance = float('inf')
    closest_color = 'gray'
    
    for color_name, (cr, cg, cb) in color_map.items():
        distance = ((r - cr) ** 2 + (g - cg) ** 2 + (b - cb) ** 2) ** 0.5
        if distance < min_distance:
            min_distance = distance
            closest_color = color_name
    
    return closest_color

def format_file_size(size_bytes: int) -> str:
    """Format file size in human-readable format."""
    if size_bytes == 0:
        return "0B"
    
    size_names = ["B", "KB", "MB", "GB"]
    i = 0
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024
        i += 1
    
    return f"{size_bytes:.1f}{size_names[i]}"

def validate_image_format(filename: str, supported_formats: list) -> bool:
    """Validate if the image format is supported."""
    if not filename:
        return False
    
    extension = filename.lower().split('.')[-1]
    return extension in [fmt.lower() for fmt in supported_formats]

def create_search_query_embedding(query: str) -> str:
    """Preprocess search query for better matching."""
    query = query.lower().strip()
    
    if query.startswith('text:'):
        return query[5:].strip()
    elif query.startswith('color:'):
        return query[6:].strip()
    elif query.startswith('object:'):
        return query[7:].strip()
    
    return query