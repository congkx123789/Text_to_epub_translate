from PIL import Image, ImageDraw, ImageFont
import os
import random
import io

def get_font(size: int) -> ImageFont.FreeTypeFont:
    """Attempts to load a Chinese-supporting font, falling back to default if unavailable."""
    # Common Windows Chinese fonts
    font_paths = [
        "msyh.ttc",       # Microsoft YaHei
        "simhei.ttf",     # SimHei
        "simsun.ttc",     # SimSun
        "/System/Library/Fonts/PingFang.ttc", # Mac OS
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc" # Linux
    ]
    
    for font_path in font_paths:
        try:
            return ImageFont.truetype(font_path, size)
        except IOError:
            continue
            
    # Fallback to default if no Chinese font is found (characters might not render correctly)
    return ImageFont.load_default()

def wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int, draw: ImageDraw.ImageDraw) -> list[str]:
    """Wraps text to fit within a given width."""
    lines = []
    # If font doesn't have getlength (like default font), we approximate or don't wrap perfectly
    if not hasattr(font, 'getlength'):
        # rough approximation
        chars_per_line = max(1, max_width // 20)
        for i in range(0, len(text), chars_per_line):
            lines.append(text[i:i+chars_per_line])
        return lines

    if font.getlength(text) <= max_width:
        return [text]

    current_line = ""
    for char in text:
        test_line = current_line + char
        if font.getlength(test_line) <= max_width:
            current_line = test_line
        else:
            if current_line:
                lines.append(current_line)
            current_line = char
    if current_line:
        lines.append(current_line)
    return lines

def generate_cover(title: str, author: str, width: int = 600, height: int = 900) -> bytes:
    """
    Generates a cover image (600x900 default) using PIL.
    Returns JPEG bytes.
    """
    # 1. Background (Gradient or solid color)
    # Pick a random dark aesthetic color pair
    color_pairs = [
        ((41, 50, 60), (72, 85, 99)),
        ((15, 32, 39), (32, 58, 67)),
        ((35, 37, 38), (65, 67, 69)),
        ((20, 30, 48), (36, 59, 85)),
        ((44, 62, 80), (52, 152, 219)) # dark blue to lighter blue
    ]
    bg_start, bg_end = random.choice(color_pairs)

    img = Image.new('RGB', (width, height))
    draw = ImageDraw.Draw(img)

    # Simple vertical gradient
    for y in range(height):
        r = int(bg_start[0] + (bg_end[0] - bg_start[0]) * y / height)
        g = int(bg_start[1] + (bg_end[1] - bg_start[1]) * y / height)
        b = int(bg_start[2] + (bg_end[2] - bg_start[2]) * y / height)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Add a border
    border_margin = 30
    draw.rectangle(
        [border_margin, border_margin, width - border_margin, height - border_margin],
        outline=(255, 255, 255, 100),
        width=3
    )

    # 2. Typography
    title_font_size = 60
    author_font_size = 30
    
    title_font = get_font(title_font_size)
    author_font = get_font(author_font_size)

    # Draw Title
    max_text_width = width - (border_margin * 4)
    title_lines = wrap_text(title, title_font, max_text_width, draw)
    
    # Calculate total height of title block
    # Approximating line height
    line_height = title_font_size * 1.2
    title_block_height = len(title_lines) * line_height
    
    start_y = height * 0.3 # start at 30% height
    
    for i, line in enumerate(title_lines):
        # Calculate X to center text
        if hasattr(title_font, 'getlength'):
            line_width = title_font.getlength(line)
        else:
            line_width = len(line) * 10 # rough guess
            
        x = (width - line_width) / 2
        y = start_y + i * line_height
        
        # Shadow
        draw.text((x + 2, y + 2), line, font=title_font, fill=(0, 0, 0))
        # Text
        draw.text((x, y), line, font=title_font, fill=(255, 255, 255))

    # Draw Author
    if hasattr(author_font, 'getlength'):
        author_width = author_font.getlength(author)
    else:
        author_width = len(author) * 10
        
    author_x = (width - author_width) / 2
    author_y = height * 0.75 # at 75% height
    
    draw.text((author_x, author_y), author, font=author_font, fill=(220, 220, 220))

    # Add a subtle label
    label = "Novel2Epub Generated"
    label_font = get_font(20)
    if hasattr(label_font, 'getlength'):
        label_w = label_font.getlength(label)
    else:
        label_w = len(label) * 8
    draw.text(((width - label_w) / 2, height - border_margin - 30), label, font=label_font, fill=(150, 150, 150))

    # Save to bytes
    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format='JPEG', quality=85)
    return img_byte_arr.getvalue()
