#!/usr/bin/env python3
import os
import argparse
import qrcode
from PIL import Image

def generate_qr(target_url: str, output_path: str, fill_color: str = "#4F46E5", back_color: str = "#FFFFFF"):
    """
    Generates a high-quality, customized QR code pointing to target_url.
    - Uses 4F46E5 (Indigo) as default matching our brand colors.
    - Saves high-res PNG.
    """
    print(f"Generating QR Code for target: {target_url}")
    
    # Configure QR code properties
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H, # High error correction to allow logos/custom style
        box_size=10,
        border=4,
    )
    
    qr.add_data(target_url)
    qr.make(fit=True)

    # Render QR code image
    img = qr.make_image(fill_color=fill_color, back_color=back_color).convert('RGB')
    
    # Save the output
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', exist_ok=True)
    img.save(output_path)
    print(f"✅ QR Code saved successfully to: {output_path}")
    print(f"📐 Resolution: {img.size[0]}x{img.size[1]} pixels.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Programmatic Campaign QR Code Generator")
    parser.add_argument(
        "--url", 
        type=str, 
        default="http://localhost:8000/api/scan/demo-campaign-id-123",
        help="Target redirect URL (e.g., your API endpoint with campaign_id)"
    )
    parser.add_argument(
        "--output", 
        type=str, 
        default="campaign_qr_code.png",
        help="Path where output image will be saved"
    )
    parser.add_argument(
        "--color", 
        type=str, 
        default="#4F46E5",
        help="Hex color for QR code boxes (default matching our brand: #4F46E5)"
    )
    
    args = parser.parse_args()
    generate_qr(args.url, args.output, fill_color=args.color)
