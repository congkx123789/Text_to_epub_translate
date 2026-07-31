import argparse
import sys
import os

from converter.text_extractor import extract_text_from_file
from converter.header_cleaner import clean_and_extract_metadata
from converter.chapter_parser import parse_chapters
from converter.cover_generator import generate_cover
from converter.multi_exporter import Exporter

def do_convert(args):
    input_file = args.input
    if not os.path.exists(input_file):
        print(f"Error: Input file '{input_file}' not found.")
        sys.exit(1)

    print(f"Extracting text from: {input_file}...")
    try:
        raw_text, filename, encoding = extract_text_from_file(input_file)
        print(f"Extracted '{filename}' using encoding '{encoding}'. Length: {len(raw_text)} chars.")
    except Exception as e:
        print(f"Extraction failed: {e}")
        sys.exit(1)

    print("Cleaning text and extracting metadata...")
    metadata, clean_body = clean_and_extract_metadata(raw_text, default_title=filename)
    print(f"Title: {metadata['title']}")
    print(f"Author: {metadata['author']}")
    print(f"Description length: {len(metadata.get('description', ''))} chars")

    print("Parsing chapters...")
    chapters = parse_chapters(clean_body)
    print(f"Found {len(chapters)} chapters.")

    print("Generating cover image...")
    cover_bytes = generate_cover(metadata['title'], metadata['author'])

    exporter = Exporter(metadata, chapters, cover_bytes)
    
    out_format = args.format.lower()
    out_file = args.output
    if not out_file:
        base = os.path.splitext(os.path.basename(input_file))[0]
        out_file = f"{base}.{out_format}"

    print(f"Exporting to {out_format.upper()} at {out_file}...")
    try:
        if out_format == 'epub':
            exporter.export_epub(out_file)
        elif out_format == 'txt':
            exporter.export_txt(out_file)
        elif out_format == 'html':
            exporter.export_html(out_file)
        else:
            print(f"Unsupported format: {out_format}")
            sys.exit(1)
        print("Success!")
    except Exception as e:
        print(f"Export failed: {e}")
        sys.exit(1)

def do_server(args):
    import uvicorn
    print(f"Starting Web Server on {args.host}:{args.port}...")
    uvicorn.run("app:app", host=args.host, port=args.port, reload=True)

def main():
    parser = argparse.ArgumentParser(description="Novel2Epub - Chinese Novel Zip/Txt to EPUB Converter")
    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # convert command
    parser_convert = subparsers.add_parser("convert", help="Convert a file from CLI")
    parser_convert.add_argument("input", help="Path to input .zip or .txt file")
    parser_convert.add_argument("-o", "--output", help="Output file path (optional)", default=None)
    parser_convert.add_argument("-f", "--format", choices=['epub', 'txt', 'html'], default='epub', help="Output format")

    # server command
    parser_server = subparsers.add_parser("server", help="Start the Web Dashboard")
    parser_server.add_argument("--host", default="127.0.0.1", help="Host address")
    parser_server.add_argument("--port", type=int, default=8000, help="Port number")

    args = parser.parse_args()

    if args.command == "convert":
        do_convert(args)
    elif args.command == "server":
        do_server(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
