import argparse
import sys
from pathlib import Path
from core.headless_service import HeadlessOCRService
from ocr_engine.factory import OCREngineFactory


def main():
    parser = argparse.ArgumentParser(
        description="Standalone Headless OCR Engine (CLI / AI Integration)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python cli.py --image invoice.png
  python cli.py --image invoice.png --output result.txt
  python cli.py --image scan.jpg --format json --output result.json
  python cli.py --image document.png --preprocess --engine rapidocr
        """
    )

    parser.add_argument(
        "--image", "-i",
        required=True,
        type=str,
        help="Path to the input image file (PNG, JPG, BMP, TIFF, WebP, etc.)"
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="Path to save the output file (Optional, prints to stdout if omitted)"
    )
    parser.add_argument(
        "--format", "-f",
        choices=["txt", "json", "md"],
        default="txt",
        help="Export format type (default: txt)"
    )
    parser.add_argument(
        "--engine", "-e",
        choices=OCREngineFactory.get_available_engines() or ["rapidocr", "tesseract"],
        default="rapidocr",
        help="OCR engine backend (default: rapidocr)"
    )
    parser.add_argument(
        "--preprocess", "-p",
        action="store_true",
        help="Enable automatic image enhancement and contrast boost before OCR"
    )
    parser.add_argument(
        "--binarize", "-b",
        action="store_true",
        help="Apply adaptive Otsu thresholding (binarization)"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Print detailed execution metrics (confidence, duration, word count)"
    )

    args = parser.parse_args()

    image_path = Path(args.image)
    if not image_path.exists():
        print(f"Error: Input image file '{args.image}' not found.", file=sys.stderr)
        sys.exit(1)

    try:
        service = HeadlessOCRService(engine_name=args.engine)
        result = service.process(
            source=image_path,
            preprocess=args.preprocess,
            binarize=args.binarize,
            output_path=args.output,
            format_type=args.format
        )

        if args.verbose:
            print("=" * 60)
            print(f"Engine:             {result.engine_name}")
            print(f"Image Dimensions:   {result.image_width}x{result.image_height} px")
            print(f"Average Confidence: {result.average_confidence * 100:.1f}%")
            print(f"Words Extracted:    {result.word_count}")
            print(f"Processing Time:    {result.duration_seconds:.3f}s")
            print("=" * 60)

        if args.output:
            print(f"Success: OCR extracted text saved to '{args.output}'")
        else:
            print(result.text)

    except Exception as e:
        print(f"Execution Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
