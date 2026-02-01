"""
Bank Statement Processor for DhanDost Financial Assistant
Analyzes bank statements (PDF/CSV) using Amazon Bedrock and extracts transactions

This module enables users to upload their bank statements during onboarding
and automatically populate their transaction history from day one.
"""

import json
import boto3
import os
import re
import base64
import hashlib
from datetime import datetime
from decimal import Decimal
from typing import List, Dict, Any, Optional, Tuple
import uuid


# Configuration
REGION = os.environ.get('AWS_REGION', 'us-west-2')
TRANSACTIONS_TABLE = os.environ.get('TRANSACTIONS_TABLE', 'dhandost_transactions')
S3_BUCKET = os.environ.get('STATEMENTS_BUCKET', 'dhandost-bank-statements')

# Initialize AWS clients
dynamodb = boto3.resource('dynamodb', region_name=REGION)
bedrock_runtime = boto3.client('bedrock-runtime', region_name=REGION)
s3_client = boto3.client('s3', region_name=REGION)
textract = boto3.client('textract', region_name=REGION)


# Category classification keywords
CATEGORY_KEYWORDS = {
    'groceries': ['grocery', 'supermarket', 'bigbasket', 'dmart', 'reliance fresh', 'more', 'nature basket', 'fresh', 'vegetables', 'walmart', 'costco', 'whole foods'],
    'dining': ['restaurant', 'cafe', 'coffee', 'starbucks', 'zomato', 'swiggy', 'food', 'dominos', 'pizza', 'mcdonalds', 'kfc', 'burger'],
    'transportation': ['uber', 'ola', 'rapido', 'petrol', 'fuel', 'parking', 'metro', 'irctc', 'railway', 'redbus', 'gas', 'lyft'],
    'utilities': ['electric', 'water', 'gas bill', 'internet', 'broadband', 'jio', 'airtel', 'vi ', 'bsnl', 'tata power', 'bescom'],
    'entertainment': ['netflix', 'spotify', 'prime', 'hotstar', 'disney', 'movie', 'pvr', 'inox', 'gaming', 'playstation', 'steam'],
    'shopping': ['amazon', 'flipkart', 'myntra', 'ajio', 'nykaa', 'meesho', 'target', 'mall', 'clothing', 'fashion'],
    'healthcare': ['pharmacy', 'apollo', 'medplus', '1mg', 'pharmeasy', 'doctor', 'hospital', 'medical', 'dental', 'health'],
    'education': ['udemy', 'coursera', 'school', 'college', 'university', 'tuition', 'book', 'unacademy', 'byju'],
    'housing': ['rent', 'mortgage', 'maintenance', 'society', 'property', 'home'],
    'income': ['salary', 'credited', 'credit', 'deposit', 'refund', 'dividend', 'interest', 'bonus', 'neft cr', 'imps cr', 'upi cr'],
    'transfer': ['transfer', 'neft', 'imps', 'upi', 'rtgs', 'wire', 'self', 'atm'],
    'subscriptions': ['subscription', 'membership', 'premium', 'monthly', 'renewal'],
    'investments': ['mutual fund', 'sip', 'zerodha', 'groww', 'upstox', 'stock', 'crypto', 'investment'],
    'personal_care': ['salon', 'spa', 'gym', 'fitness', 'beauty', 'haircut', 'grooming'],
    'emi': ['emi', 'loan', 'installment', 'bajaj', 'hdfc loan', 'vehicle', 'car loan', 'home loan'],
    'insurance': ['insurance', 'lic', 'icici prudential', 'hdfc life', 'policy', 'premium'],
    'other': []
}


class BankStatementProcessor:
    """
    Processes bank statements using Amazon Bedrock for intelligent parsing
    and transaction extraction.
    """
    
    def __init__(self):
        self.model_id = "anthropic.claude-3-sonnet-20240229-v1:0"
        # Use Claude Sonnet 4.5 via inference profile for document understanding (supports PDF directly)
        self.document_model_id = "us.anthropic.claude-sonnet-4-5-20250929-v1:0"
        
    def process_statement(
        self,
        file_content: bytes,
        file_type: str,
        user_id: str,
        bank_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Main entry point for processing bank statements.
        
        Args:
            file_content: Raw file bytes
            file_type: 'csv' or 'pdf'
            user_id: User ID for multi-tenant isolation
            bank_name: Optional bank name for better parsing
            
        Returns:
            Dict with extracted transactions and processing summary
        """
        try:
            if file_type.lower() == 'csv':
                transactions = self._process_csv(file_content, bank_name)
            elif file_type.lower() == 'pdf':
                transactions = self._process_pdf(file_content, bank_name)
            else:
                raise ValueError(f"Unsupported file type: {file_type}")
            
            # Enrich and categorize transactions
            enriched_transactions = self._enrich_transactions(transactions, user_id)
            
            # Save to DynamoDB
            saved_count = self._save_transactions(enriched_transactions, user_id)
            
            return {
                'success': True,
                'transactions_found': len(transactions),
                'transactions_saved': saved_count,
                'transactions': enriched_transactions[:10],  # Return sample
                'summary': self._generate_import_summary(enriched_transactions)
            }
            
        except Exception as e:
            print(f"Error processing statement: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'error': str(e),
                'transactions_found': 0,
                'transactions_saved': 0
            }
    
    def _process_csv(self, file_content: bytes, bank_name: Optional[str]) -> List[Dict]:
        """Process CSV bank statement using Claude Sonnet 4.5."""
        import csv
        from io import StringIO
        
        # Decode CSV content
        try:
            content = file_content.decode('utf-8')
        except UnicodeDecodeError:
            content = file_content.decode('latin-1')
        
        # Use Claude Sonnet 4.5 to intelligently parse the CSV
        user_message = f"""Analyze this bank statement CSV and extract ALL transactions.

Bank: {bank_name or 'Unknown'}

For each transaction, identify:
1. Date (in DD-MMM-YYYY or similar format)
2. Description/Narration (merchant, transaction type)
3. Debit amount (money going OUT)
4. Credit amount (money coming IN)

IMPORTANT RULES:
- Extract EVERY transaction you see, don't skip any
- Look for columns: Date, Particulars/Description, Debit, Credit, Balance
- Debit = expense (money out), Credit = income (money in)
- **SKIP these non-transactions:**
  - "B/F" or "B/F..." (Balance Forward - opening balance)
  - Header rows
  - Account summary information
- Amounts may have commas (e.g., 30,000.00)
- Only extract actual transactions with real debit or credit amounts

Return ONLY valid JSON in this exact format:
{{
  "transactions": [
    {{
      "date": "30-DEC-2025",
      "description": "NEFT CR-HDFC0000240-SURVEYSPARROW PVT LTD",
      "debit": 0,
      "credit": 30000.00,
      "type": "credit"
    }},
    {{
      "date": "30-DEC-2025",
      "description": "UPI-DR-108872468626-KARUMURI KARTHIKEYA",
      "debit": 2000.00,
      "credit": 0,
      "type": "debit"
    }}
  ]
}}

CSV Content:
{content[:20000]}"""  # Limit to avoid token limits
        
        try:
            # Use Claude Sonnet 4.5 via inference profile
            response = bedrock_runtime.invoke_model(
                modelId=self.document_model_id,
                body=json.dumps({
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": 16000,
                    "temperature": 0.1,
                    "messages": [
                        {
                            "role": "user",
                            "content": user_message
                        }
                    ]
                }),
                contentType="application/json",
                accept="application/json"
            )
            
            response_body = json.loads(response['body'].read())
            
            # Extract the generated text from Claude's response
            generated_text = ""
            if 'content' in response_body:
                for content_block in response_body['content']:
                    if content_block.get('type') == 'text':
                        generated_text += content_block.get('text', '')
            
            print(f"Claude CSV response (first 500 chars): {generated_text[:500]}")
            
            # Extract JSON from response
            transactions_data = self._extract_json_from_response(generated_text)
            raw_transactions = transactions_data.get('transactions', [])
            
            if not raw_transactions:
                print("No transactions found, trying fallback CSV parser")
                return self._fallback_csv_parse(content)
            
            print(f"Claude extracted {len(raw_transactions)} raw transactions from CSV")
            
            # Normalize transactions
            normalized = []
            for txn in raw_transactions:
                debit = float(txn.get('debit', 0) or 0)
                credit = float(txn.get('credit', 0) or 0)
                
                # Determine amount and type
                if credit > 0:
                    amount = credit
                    txn_type = 'credit'
                elif debit > 0:
                    amount = debit
                    txn_type = 'debit'
                else:
                    continue  # Skip if no amount
                
                normalized.append({
                    'date': txn.get('date', ''),
                    'description': txn.get('description', ''),
                    'amount': amount,
                    'type': txn_type
                })
            
            return normalized
            
        except Exception as e:
            print(f"Claude CSV parsing error: {e}")
            import traceback
            traceback.print_exc()
            # Fallback to basic CSV parsing
            return self._fallback_csv_parse(content)
    
    def _process_pdf(self, file_content: bytes, bank_name: Optional[str]) -> List[Dict]:
        """Process PDF bank statement using Claude's document understanding."""
        
        # Method 1: Use Claude 4.5 Sonnet with direct PDF document understanding
        try:
            print("Processing PDF with Claude 4.5 Sonnet document understanding...")
            transactions = self._extract_pdf_with_claude_document(file_content, bank_name)
            if transactions:
                print(f"Claude document understanding extracted {len(transactions)} transactions")
                return transactions
        except Exception as e:
            print(f"Claude document understanding failed: {e}")
            import traceback
            traceback.print_exc()
        
        # Method 2: Fallback to text extraction methods
        extracted_text = ""
        
        # Try PyPDF2 first (no AWS dependency, works locally)
        try:
            extracted_text = self._extract_pdf_with_pypdf(file_content)
            if extracted_text and len(extracted_text) > 100:
                print(f"PyPDF2 extracted {len(extracted_text)} characters")
        except Exception as e:
            print(f"PyPDF2 extraction failed: {e}")
        
        # Try AWS Textract if PyPDF2 failed
        if not extracted_text:
            try:
                # Use Textract to extract text with table analysis
                textract_response = textract.analyze_document(
                    Document={'Bytes': file_content},
                    FeatureTypes=['TABLES']
                )
                
                # Try to extract table data first (better for structured statements)
                tables = []
                for block in textract_response.get('Blocks', []):
                    if block['BlockType'] == 'TABLE':
                        tables.append(block)
                
                # If tables found, extract them
                if tables:
                    print(f"Found {len(tables)} tables in PDF")
                    # Extract table cells
                    cells = {}
                    for block in textract_response.get('Blocks', []):
                        if block['BlockType'] == 'CELL':
                            row_index = block.get('RowIndex', 0)
                            col_index = block.get('ColumnIndex', 0)
                            if row_index not in cells:
                                cells[row_index] = {}
                            cells[row_index][col_index] = []
                            
                            # Get cell content
                            if 'Relationships' in block:
                                for relationship in block['Relationships']:
                                    if relationship['Type'] == 'CHILD':
                                        for child_id in relationship['Ids']:
                                            # Find the word block
                                            for word_block in textract_response.get('Blocks', []):
                                                if word_block['Id'] == child_id and word_block['BlockType'] == 'WORD':
                                                    cells[row_index][col_index].append(word_block.get('Text', ''))
                    
                    # Convert cells to text
                    text_blocks = []
                    for row_idx in sorted(cells.keys()):
                        row_text = []
                        for col_idx in sorted(cells[row_idx].keys()):
                            cell_text = ' '.join(cells[row_idx][col_idx])
                            row_text.append(cell_text)
                        text_blocks.append(' | '.join(row_text))
                    
                    extracted_text = '\n'.join(text_blocks)
                
                # Fallback to line extraction if no tables or table extraction failed
                if not extracted_text:
                    text_blocks = []
                    for block in textract_response.get('Blocks', []):
                        if block['BlockType'] == 'LINE':
                            text_blocks.append(block.get('Text', ''))
                    extracted_text = '\n'.join(text_blocks)
                
                print(f"Textract extracted {len(extracted_text)} characters")
                
            except Exception as e:
                print(f"Textract error: {e}")
                import traceback
                traceback.print_exc()
        
        # Method 3: Try Bedrock PDF extraction if both PyPDF2 and Textract failed
        if not extracted_text:
            try:
                extracted_text = self._extract_pdf_with_bedrock(file_content)
            except Exception as e:
                print(f"Bedrock PDF extraction failed: {e}")
        
        if not extracted_text:
            raise ValueError("Could not extract text from PDF")
        
        print(f"First 500 chars of extracted text: {extracted_text[:500]}")
        
        # Use Bedrock to parse the extracted text
        return self._parse_extracted_text(extracted_text, bank_name)
    
    def _extract_pdf_with_claude_document(self, file_content: bytes, bank_name: Optional[str]) -> List[Dict]:
        """
        Use Claude 4.5 Sonnet's native document understanding to extract transactions.
        This is the most reliable method - Claude can read PDFs directly.
        """
        try:
            # Encode PDF as base64
            pdf_base64 = base64.standard_b64encode(file_content).decode('utf-8')
            
            # Create the message for Claude
            user_message = f"""Analyze this bank statement PDF and extract ALL transactions.

Bank: {bank_name or 'Unknown'}

For each transaction, identify:
1. Date (in DD-MMM-YYYY or similar format)
2. Description/Narration (merchant, transaction type like UPI/NEFT/IMPS)
3. Debit amount (money going OUT)
4. Credit amount (money coming IN)

IMPORTANT RULES:
- Extract EVERY transaction you see, don't skip any
- Look for columns: Date | Particulars/Description | Debit | Credit | Balance
- Debit = expense (money out), Credit = income (money in)
- **SKIP these non-transactions:**
  - "B/F" or "B/F..." (Balance Forward - opening balance)
  - Header rows
  - Account summary information
- Include UPI, NEFT, IMPS, RTGS, Cash deposits, Interest credits, SMS charges, etc.
- Amounts may have commas (e.g., 30,000.00)
- Only extract actual transactions with real debit or credit amounts

Return ONLY valid JSON in this exact format:
{{
  "transactions": [
    {{
      "date": "30-DEC-2025",
      "description": "NEFT CR-HDFC0000240-SURVEYSPARROW PVT LTD",
      "debit": 0,
      "credit": 30000.00,
      "type": "credit"
    }},
    {{
      "date": "30-DEC-2025",
      "description": "UPI-DR-108872468626-KARUMURI KARTHIKEYA",
      "debit": 2000.00,
      "credit": 0,
      "type": "debit"
    }}
  ]
}}"""

            # Call Claude with document
            response = bedrock_runtime.invoke_model(
                modelId=self.document_model_id,
                body=json.dumps({
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": 16000,
                    "temperature": 0.1,
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "document",
                                    "source": {
                                        "type": "base64",
                                        "media_type": "application/pdf",
                                        "data": pdf_base64
                                    }
                                },
                                {
                                    "type": "text",
                                    "text": user_message
                                }
                            ]
                        }
                    ]
                }),
                contentType="application/json",
                accept="application/json"
            )
            
            response_body = json.loads(response['body'].read())
            
            # Extract the generated text from Claude's response
            generated_text = ""
            if 'content' in response_body:
                for content_block in response_body['content']:
                    if content_block.get('type') == 'text':
                        generated_text += content_block.get('text', '')
            
            if not generated_text:
                print(f"No text in Claude response: {response_body.keys()}")
                return []
            
            print(f"Claude response (first 500 chars): {generated_text[:500]}")
            
            # Parse JSON from response
            transactions_data = self._extract_json_from_response(generated_text)
            raw_transactions = transactions_data.get('transactions', [])
            
            if not raw_transactions:
                print(f"No transactions found in JSON. Full response: {generated_text[:1000]}")
                return []
            
            print(f"Claude extracted {len(raw_transactions)} raw transactions")
            
            # Normalize transactions
            normalized = []
            for txn in raw_transactions:
                debit = float(txn.get('debit', 0) or 0)
                credit = float(txn.get('credit', 0) or 0)
                
                # Determine amount and type
                if credit > 0:
                    amount = credit
                    txn_type = 'credit'
                elif debit > 0:
                    amount = debit
                    txn_type = 'debit'
                else:
                    continue  # Skip if no amount
                
                normalized.append({
                    'date': txn.get('date', ''),
                    'description': txn.get('description', ''),
                    'amount': amount,
                    'type': txn_type
                })
            
            return normalized
            
        except Exception as e:
            print(f"Error in Claude document understanding: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def _extract_pdf_with_vision(self, file_content: bytes, bank_name: Optional[str]) -> List[Dict]:
        """
        Convert PDF pages to images and use Llama 3.2 Vision to extract transactions.
        This is the most reliable method for bank statements.
        """
        images = []
        
        # Try PyMuPDF (fitz) first - no poppler dependency needed
        try:
            import fitz  # PyMuPDF
            import io
            from PIL import Image
            
            print("Converting PDF to images using PyMuPDF...")
            pdf_document = fitz.open(stream=file_content, filetype="pdf")
            
            for page_num in range(len(pdf_document)):
                page = pdf_document[page_num]
                # Render page to pixmap (image)
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x zoom for better quality
                # Convert to PIL Image
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                images.append(img)
            
            pdf_document.close()
            print(f"Converted PDF to {len(images)} page images using PyMuPDF")
            
        except ImportError:
            print("PyMuPDF not available, trying pdf2image...")
            # Fallback to pdf2image (requires poppler)
            try:
                from pdf2image import convert_from_bytes
                from PIL import Image
                import io
                
                # Convert PDF to images (one per page)
                print("Converting PDF to images using pdf2image...")
                images = convert_from_bytes(file_content, dpi=200)
                print(f"Converted PDF to {len(images)} page images using pdf2image")
            except Exception as e:
                print(f"pdf2image failed: {e}")
                return []
        except Exception as e:
            print(f"PyMuPDF failed: {e}")
            return []
        
        if not images:
            print("No images extracted from PDF")
            return []
        
        all_transactions = []
        
        try:
            import io
            
            # Process each page
            for page_num, image in enumerate(images, 1):
                print(f"Processing page {page_num}/{len(images)}...")
                
                # Convert PIL Image to bytes
                img_byte_arr = io.BytesIO()
                image.save(img_byte_arr, format='PNG')
                img_bytes = img_byte_arr.getvalue()
                
                # Encode image as base64
                img_base64 = base64.standard_b64encode(img_bytes).decode('utf-8')
                
                # Use Llama 3.2 Vision to extract transactions from this page
                page_transactions = self._extract_transactions_from_image(
                    img_base64, 
                    bank_name, 
                    page_num
                )
                
                if page_transactions:
                    print(f"Page {page_num}: Found {len(page_transactions)} transactions")
                    all_transactions.extend(page_transactions)
                else:
                    print(f"Page {page_num}: No transactions found")
            
            return all_transactions
            
        except Exception as e:
            print(f"Vision extraction error: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def _extract_transactions_from_image(
        self, 
        image_base64: str, 
        bank_name: Optional[str],
        page_num: int
    ) -> List[Dict]:
        """Extract transactions from a bank statement page image using Llama 3.2 Vision."""
        
        # Format prompt in Llama 3 instruction format
        user_message = f"""Analyze this bank statement page image and extract ALL transactions.

Bank: {bank_name or 'Unknown'}
Page: {page_num}

For each transaction, identify:
1. Date (in DD-MMM-YYYY or similar format)
2. Description/Narration (merchant, transaction type like UPI/NEFT/IMPS)
3. Debit amount (money going OUT)
4. Credit amount (money coming IN)

IMPORTANT RULES:
- Extract EVERY transaction you see, don't skip any
- Look for columns: Date | Particulars/Description | Debit | Credit | Balance
- Debit = expense (money out), Credit = income (money in)
- Skip header rows like "B/F" (Balance Forward)
- Include UPI, NEFT, IMPS, RTGS, Cash deposits, Interest credits, etc.

Return ONLY valid JSON in this exact format:
{{
  "transactions": [
    {{
      "date": "30-DEC-2025",
      "description": "NEFT CR-HDFC0000240-SURVEYSPARROW PVT LTD",
      "debit": 0,
      "credit": 30000.00,
      "type": "credit"
    }},
    {{
      "date": "30-DEC-2025",
      "description": "UPI-DR-108872468626-KARUMURI KARTHIKEYA",
      "debit": 2000.00,
      "credit": 0,
      "type": "debit"
    }}
  ]
}}"""

        # Format prompt with Llama 3 instruction template
        formatted_prompt = f"""<|begin_of_text|><|start_header_id|>user<|end_header_id|>

{user_message}<|eot_id|><|start_header_id|>assistant<|end_header_id|>

"""

        try:
            # Call Llama 3.2 Vision model with correct format
            # According to AWS docs, Llama 3.2 supports images parameter
            native_request = {
                "prompt": formatted_prompt,
                "images": [image_base64],  # List of base64 encoded images
                "max_gen_len": 4096,
                "temperature": 0.1,
                "top_p": 0.9
            }
            
            response = bedrock_runtime.invoke_model(
                modelId=self.vision_model_id,
                body=json.dumps(native_request),
                contentType="application/json",
                accept="application/json"
            )
            
            response_body = json.loads(response['body'].read())
            
            # Extract the generated text (Llama returns 'generation' field)
            generated_text = response_body.get('generation', '')
            
            if not generated_text:
                print(f"No generation in response: {response_body.keys()}")
                return []
            
            print(f"Model response (first 500 chars): {generated_text[:500]}")
            
            # Parse JSON from response
            transactions_data = self._extract_json_from_response(generated_text)
            raw_transactions = transactions_data.get('transactions', [])
            
            if not raw_transactions:
                print(f"No transactions found in JSON. Full response: {generated_text[:1000]}")
                return []
            
            # Normalize transactions
            normalized = []
            for txn in raw_transactions:
                debit = float(txn.get('debit', 0) or 0)
                credit = float(txn.get('credit', 0) or 0)
                
                # Determine amount and type
                if credit > 0:
                    amount = credit
                    txn_type = 'credit'
                elif debit > 0:
                    amount = debit
                    txn_type = 'debit'
                else:
                    continue  # Skip if no amount
                
                normalized.append({
                    'date': txn.get('date', ''),
                    'description': txn.get('description', ''),
                    'amount': amount,
                    'type': txn_type
                })
            
            return normalized
            
        except Exception as e:
            print(f"Error extracting from image: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def _extract_pdf_with_pypdf(self, file_content: bytes) -> str:
        """Extract text from PDF using PyPDF2 library."""
        try:
            from PyPDF2 import PdfReader
            from io import BytesIO
            
            pdf_file = BytesIO(file_content)
            pdf_reader = PdfReader(pdf_file)
            
            text_parts = []
            for page in pdf_reader.pages:
                text = page.extract_text()
                if text:
                    text_parts.append(text)
            
            return '\n'.join(text_parts)
            
        except ImportError:
            print("PyPDF2 not installed, trying pdfplumber")
            # Try pdfplumber as alternative
            try:
                import pdfplumber
                from io import BytesIO
                
                pdf_file = BytesIO(file_content)
                text_parts = []
                
                with pdfplumber.open(pdf_file) as pdf:
                    for page in pdf.pages:
                        text = page.extract_text()
                        if text:
                            text_parts.append(text)
                
                return '\n'.join(text_parts)
            except ImportError:
                print("Neither PyPDF2 nor pdfplumber installed")
                return ""
        except Exception as e:
            print(f"PyPDF extraction error: {e}")
            return ""
    
    def _extract_pdf_with_bedrock(self, file_content: bytes) -> str:
        """Use Bedrock Claude's vision capability to read PDF."""
        # Encode PDF as base64
        pdf_base64 = base64.standard_b64encode(file_content).decode('utf-8')
        
        try:
            response = bedrock_runtime.invoke_model(
                modelId=self.model_id,
                body=json.dumps({
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": 16000,
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "document",
                                    "source": {
                                        "type": "base64",
                                        "media_type": "application/pdf",
                                        "data": pdf_base64
                                    }
                                },
                                {
                                    "type": "text",
                                    "text": "Extract all text from this bank statement document, preserving the table structure. Focus on transaction dates, descriptions, and amounts."
                                }
                            ]
                        }
                    ]
                }),
                contentType="application/json",
                accept="application/json"
            )
            
            response_body = json.loads(response['body'].read())
            return response_body.get('content', [{}])[0].get('text', '')
            
        except Exception as e:
            print(f"Bedrock PDF extraction error: {e}")
            return ""
    
    def _parse_extracted_text(self, text: str, bank_name: Optional[str]) -> List[Dict]:
        """Parse extracted text to find transactions using Bedrock."""
        
        system_prompt = """You are a financial data extraction expert specializing in Indian bank statements. Analyze this bank statement text and extract all transactions.

IMPORTANT: Indian bank statements often have:
- Dates in DD-MMM-YYYY format (e.g., 25-DEC-2025, 30-JAN-2026)
- Transactions split across multiple lines
- Separate Debit and Credit columns
- Time stamps before dates
- Reference numbers and transaction IDs

For each transaction found, identify:
1. Date (convert to YYYY-MM-DD format, handle DD-MMM-YYYY format)
2. Description/Narration (combine all description lines, merchant or transaction details)
3. Amount (as a positive number from either Debit or Credit column)
4. Transaction type:
   - "credit" for money coming IN (salary, deposits, refunds, NEFT CR, IMPS CR, UPI CR, Cash deposits)
   - "debit" for money going OUT (purchases, payments, withdrawals, UPI DR, NEFT DR, Cash withdrawals)

Look for patterns like:
- "NEFT CR" = credit transaction
- "UPI-DR" = debit transaction
- "CASH DEP" = credit transaction
- Amounts in separate columns (Debit | Credit | Balance)

Return ONLY a valid JSON object:
{
  "transactions": [
    {
      "date": "2025-12-30",
      "description": "NEFT CR-HDFC0000240-SURVEYSPARROW PVT LTD-Boddu Ma",
      "amount": 30000.00,
      "type": "credit"
    },
    {
      "date": "2025-12-30",
      "description": "UPI-DR-108872468626-KARUMURI KARTHIKEYA",
      "amount": 2000.00,
      "type": "debit"
    }
  ]
}

Important rules:
1. Extract ALL transactions you can find (ignore B/F balance forward, ignore SMS charges unless significant)
2. Use actual dates from the document, convert DD-MMM-YYYY to YYYY-MM-DD
3. Amounts should be positive numbers regardless of credit/debit
4. Combine multi-line descriptions into one description
5. Look for transaction indicators like UPI, NEFT, IMPS, RTGS, CASH DEP, etc.
6. The Debit column shows money OUT, Credit column shows money IN"""

        try:
            response = bedrock_runtime.invoke_model(
                modelId=self.model_id,
                body=json.dumps({
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": 16000,
                    "messages": [
                        {
                            "role": "user",
                            "content": f"""Parse this bank statement and extract all transactions as JSON:

Bank: {bank_name or 'Unknown'}

Statement Text:
{text}"""
                        }
                    ],
                    "system": system_prompt
                }),
                contentType="application/json",
                accept="application/json"
            )
            
            response_body = json.loads(response['body'].read())
            assistant_message = response_body.get('content', [{}])[0].get('text', '{}')
            
            transactions_data = self._extract_json_from_response(assistant_message)
            transactions = transactions_data.get('transactions', [])
            
            # If Bedrock found no transactions, try fallback regex parser
            if not transactions:
                print("Bedrock found no transactions, trying fallback parser")
                transactions = self._fallback_statement_parse(text)
            
            return transactions
            
        except Exception as e:
            print(f"Bedrock text parsing error: {e}")
            # Try fallback parser
            return self._fallback_statement_parse(text)
    
    def _extract_json_from_response(self, text: str) -> Dict:
        """Extract JSON from model response."""
        # Try to find JSON in the response
        try:
            # First try direct parsing
            return json.loads(text)
        except json.JSONDecodeError:
            pass
        
        # Try to find JSON block
        json_patterns = [
            r'```json\s*([\s\S]*?)\s*```',
            r'```\s*([\s\S]*?)\s*```',
            r'\{[\s\S]*"transactions"[\s\S]*\}'
        ]
        
        for pattern in json_patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    json_str = match.group(1) if '```' in pattern else match.group(0)
                    return json.loads(json_str)
                except json.JSONDecodeError:
                    continue
        
        return {'transactions': []}
    
    def _fallback_csv_parse(self, content: str) -> List[Dict]:
        """Basic CSV parsing fallback."""
        import csv
        from io import StringIO
        
        transactions = []
        reader = csv.DictReader(StringIO(content))
        
        for row in reader:
            # Try to identify date, amount, description columns
            txn = {}
            
            for key, value in row.items():
                key_lower = key.lower()
                value = str(value).strip()
                
                if 'date' in key_lower:
                    txn['date'] = self._parse_date(value)
                elif any(x in key_lower for x in ['narration', 'description', 'particular', 'remark']):
                    txn['description'] = value
                elif 'debit' in key_lower or 'withdrawal' in key_lower:
                    if value and value != '0':
                        txn['amount'] = self._parse_amount(value)
                        txn['type'] = 'debit'
                elif 'credit' in key_lower or 'deposit' in key_lower:
                    if value and value != '0':
                        txn['amount'] = self._parse_amount(value)
                        txn['type'] = 'credit'
                elif 'amount' in key_lower:
                    txn['amount'] = self._parse_amount(value)
            
            if txn.get('date') and txn.get('amount'):
                if 'description' not in txn:
                    txn['description'] = 'Unknown Transaction'
                if 'type' not in txn:
                    txn['type'] = 'debit'
                transactions.append(txn)
        
        return transactions
    
    def _fallback_statement_parse(self, text: str) -> List[Dict]:
        """
        Fallback parser for Indian bank statements with regex patterns.
        Handles multi-line transactions and common Indian bank formats.
        """
        transactions = []
        lines = text.split('\n')
        
        # Pattern to match dates in DD-MMM-YYYY format
        date_pattern = r'\b(\d{1,2}[-/]\w{3}[-/]\d{4})\b'
        
        # Pattern to match amounts (Indian format with commas)
        amount_pattern = r'\b(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\b'
        
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            
            # Skip empty lines and headers
            if not line or 'Txn Date' in line or 'ACCOUNT STATEMENT' in line:
                i += 1
                continue
            
            # Look for date pattern
            date_match = re.search(date_pattern, line)
            if date_match:
                txn_date = date_match.group(1)
                
                # Collect the next few lines for description and amounts
                description_parts = []
                debit_amount = None
                credit_amount = None
                
                # Look ahead up to 5 lines for the complete transaction
                for j in range(i, min(i + 5, len(lines))):
                    current_line = lines[j].strip()
                    
                    # Extract description (before amounts)
                    if current_line and not current_line.startswith('--'):
                        # Look for transaction keywords
                        if any(keyword in current_line.upper() for keyword in 
                               ['UPI', 'NEFT', 'IMPS', 'RTGS', 'CASH', 'SMS', 'INTEREST', 'CHARGES']):
                            description_parts.append(current_line)
                        
                        # Try to find amounts (typically last 2-3 numbers on a line)
                        amounts = re.findall(amount_pattern, current_line)
                        if len(amounts) >= 2:
                            # Typically: Debit | Credit | Balance
                            # If we have 3 amounts, middle ones are debit/credit
                            if len(amounts) >= 3:
                                debit_str = amounts[-3].replace(',', '')
                                credit_str = amounts[-2].replace(',', '')
                                
                                try:
                                    debit_val = float(debit_str)
                                    if debit_val > 0:
                                        debit_amount = debit_val
                                except ValueError:
                                    pass
                                
                                try:
                                    credit_val = float(credit_str)
                                    if credit_val > 0:
                                        credit_amount = credit_val
                                except ValueError:
                                    pass
                                
                                break  # Found amounts, move to next transaction
                
                # Create transaction if we found amounts
                if debit_amount or credit_amount:
                    description = ' '.join(description_parts).strip()
                    
                    # Skip non-transaction lines
                    if description and not any(skip in description.upper() for skip in ['B/F', 'BALANCE FORWARD']):
                        txn = {
                            'date': self._parse_date(txn_date),
                            'description': description[:200],
                            'amount': debit_amount if debit_amount else credit_amount,
                            'type': 'debit' if debit_amount else 'credit'
                        }
                        
                        # Only add if amount is valid
                        if txn['amount'] and txn['amount'] > 0:
                            transactions.append(txn)
                            print(f"Fallback parser found: {txn}")
                
                i += 5  # Skip ahead since we processed multiple lines
            else:
                i += 1
        
        return transactions
    
    def _parse_date(self, date_str: str) -> str:
        """Parse various date formats to YYYY-MM-DD."""
        date_formats = [
            '%Y-%m-%d', '%d-%m-%Y', '%d/%m/%Y', '%m/%d/%Y',
            '%d-%b-%Y', '%d %b %Y', '%d-%b-%y', '%d/%m/%y',
            '%Y/%m/%d', '%d.%m.%Y', '%d-%B-%Y', '%d %B %Y'
        ]
        
        date_str = date_str.strip().upper()
        
        # Handle uppercase month abbreviations (DEC -> Dec)
        months_map = {
            'JAN': 'Jan', 'FEB': 'Feb', 'MAR': 'Mar', 'APR': 'Apr',
            'MAY': 'May', 'JUN': 'Jun', 'JUL': 'Jul', 'AUG': 'Aug',
            'SEP': 'Sep', 'OCT': 'Oct', 'NOV': 'Nov', 'DEC': 'Dec'
        }
        for month_upper, month_proper in months_map.items():
            date_str = date_str.replace(month_upper, month_proper)
        
        for fmt in date_formats:
            try:
                dt = datetime.strptime(date_str, fmt)
                return dt.strftime('%Y-%m-%d')
            except ValueError:
                continue
        
        return date_str  # Return original if parsing fails
    
    def _parse_amount(self, amount_str: str) -> float:
        """Parse amount string to float."""
        # Remove currency symbols and commas
        amount_str = re.sub(r'[₹$,\s]', '', str(amount_str))
        # Handle Indian number format (lakhs/crores)
        amount_str = amount_str.replace(',', '')
        try:
            return abs(float(amount_str))
        except ValueError:
            return 0.0
    
    def _enrich_transactions(self, transactions: List[Dict], user_id: str) -> List[Dict]:
        """Enrich transactions with categories, IDs, and proper formatting."""
        import hashlib
        
        enriched = []
        seen_hashes = set()
        
        for txn in transactions:
            # Skip invalid transactions
            if not txn.get('amount') or txn.get('amount', 0) <= 0:
                continue
            
            description = str(txn.get('description', '')).strip()
            amount = float(txn.get('amount', 0))
            txn_type_raw = str(txn.get('type', 'debit')).lower()
            txn_date = txn.get('date', datetime.now().strftime('%Y-%m-%d'))
            
            # Skip B/F (Balance Forward) - it's not a real transaction
            if description.upper() in ['B/F', 'B/F...', 'BALANCE FORWARD', 'OPENING BALANCE']:
                print(f"Skipping B/F transaction: {description}")
                continue
            
            # Create a unique hash for duplicate detection
            # Hash based on: date + amount + description (first 50 chars)
            hash_string = f"{txn_date}|{amount:.2f}|{description[:50].lower()}"
            txn_hash = hashlib.md5(hash_string.encode()).hexdigest()
            
            # Skip duplicates within this batch
            if txn_hash in seen_hashes:
                print(f"Skipping duplicate transaction: {description[:50]} - {amount}")
                continue
            
            seen_hashes.add(txn_hash)
            
            # Determine transaction type
            if txn_type_raw in ['credit', 'cr', 'c']:
                transaction_type = 'income'
            else:
                transaction_type = 'expense'
            
            # Auto-categorize
            category = self._categorize_transaction(description, transaction_type)
            
            # Extract merchant from description
            merchant = self._extract_merchant(description)
            
            enriched_txn = {
                'user_id': user_id,
                'transaction_id': str(uuid.uuid4()),
                'transaction_hash': txn_hash,  # For duplicate detection
                'amount': Decimal(str(round(amount, 2))),
                'description': description[:200],  # Limit length
                'merchant': merchant,
                'transaction_type': transaction_type,
                'category': category,
                'date': self._normalize_date(txn_date),
                'source': 'bank_statement',
                'created_at': datetime.now().isoformat(),
                'imported_at': datetime.now().isoformat()
            }
            
            enriched.append(enriched_txn)
        
        return enriched
    
    def _normalize_date(self, date_str: str) -> str:
        """Normalize date to YYYY-MM-DD format."""
        # If already in YYYY-MM-DD format, return as is
        if re.match(r'^\d{4}-\d{2}-\d{2}$', date_str):
            return date_str
        
        # Otherwise, parse and convert
        return self._parse_date(date_str)
    
    def _categorize_transaction(self, description: str, txn_type: str) -> str:
        """Auto-categorize transaction based on description."""
        text = description.lower()
        
        for category, keywords in CATEGORY_KEYWORDS.items():
            if category == 'other':
                continue
            for keyword in keywords:
                if keyword in text:
                    return category
        
        # Default based on transaction type
        if txn_type == 'income':
            return 'income'
        return 'other'
    
    def _extract_merchant(self, description: str) -> str:
        """Extract merchant name from description."""
        # Common patterns to remove
        patterns_to_remove = [
            r'(?i)UPI[-/]',
            r'(?i)NEFT[-/]',
            r'(?i)IMPS[-/]',
            r'(?i)RTGS[-/]',
            r'\d{10,}',  # Phone numbers
            r'[A-Z]{4}0[A-Z0-9]{6}',  # IFSC codes
            r'\d{2}[-/]\d{2}[-/]\d{2,4}',  # Dates
        ]
        
        merchant = description
        for pattern in patterns_to_remove:
            merchant = re.sub(pattern, '', merchant)
        
        # Clean up and take first meaningful part
        parts = [p.strip() for p in merchant.split('/') if p.strip()]
        if parts:
            return parts[0][:50]  # Limit length
        
        return description[:50]
    
    def _save_transactions(self, transactions: List[Dict], user_id: str) -> int:
        """Batch save transactions to DynamoDB with duplicate checking."""
        table = dynamodb.Table(TRANSACTIONS_TABLE)
        saved_count = 0
        skipped_count = 0
        
        # Check for existing transactions by hash
        existing_hashes = set()
        try:
            # Query existing transactions for this user
            response = table.query(
                KeyConditionExpression='user_id = :uid',
                ExpressionAttributeValues={':uid': user_id},
                ProjectionExpression='transaction_hash'
            )
            
            for item in response.get('Items', []):
                if 'transaction_hash' in item:
                    existing_hashes.add(item['transaction_hash'])
            
            print(f"Found {len(existing_hashes)} existing transaction hashes for user {user_id}")
            
        except Exception as e:
            print(f"Warning: Could not check for existing transactions: {e}")
        
        # Use batch writer for efficiency
        with table.batch_writer() as batch:
            for txn in transactions:
                try:
                    # Check if this transaction already exists
                    txn_hash = txn.get('transaction_hash')
                    if txn_hash and txn_hash in existing_hashes:
                        print(f"Skipping duplicate: {txn['description'][:50]} - ₹{txn['amount']}")
                        skipped_count += 1
                        continue
                    
                    batch.put_item(Item=txn)
                    saved_count += 1
                    
                except Exception as e:
                    print(f"Error saving transaction: {e}")
        
        if skipped_count > 0:
            print(f"Skipped {skipped_count} duplicate transactions")
        
        return saved_count
    
    def _generate_import_summary(self, transactions: List[Dict]) -> Dict:
        """Generate summary of imported transactions."""
        if not transactions:
            return {
                'total_transactions': 0,
                'total_income': 0,
                'total_expenses': 0,
                'categories': {},
                'date_range': {'start': None, 'end': None}
            }
        
        income_txns = [t for t in transactions if t['transaction_type'] == 'income']
        expense_txns = [t for t in transactions if t['transaction_type'] == 'expense']
        
        total_income = sum(float(t['amount']) for t in income_txns)
        total_expenses = sum(float(t['amount']) for t in expense_txns)
        
        # Category breakdown
        category_totals = {}
        for t in transactions:
            cat = t.get('category', 'other')
            if cat not in category_totals:
                category_totals[cat] = {'count': 0, 'total': 0}
            category_totals[cat]['count'] += 1
            category_totals[cat]['total'] += float(t['amount'])
        
        # Date range
        dates = [t.get('date', '') for t in transactions if t.get('date')]
        dates = sorted([d for d in dates if d])
        
        return {
            'total_transactions': len(transactions),
            'income_count': len(income_txns),
            'expense_count': len(expense_txns),
            'total_income': round(total_income, 2),
            'total_expenses': round(total_expenses, 2),
            'net_savings': round(total_income - total_expenses, 2),
            'categories': category_totals,
            'date_range': {
                'start': dates[0] if dates else None,
                'end': dates[-1] if dates else None
            }
        }


# Lambda handler for bank statement upload
def lambda_handler(event, context):
    """
    Lambda handler for processing uploaded bank statements.
    Expects:
    - file_content (base64 encoded)
    - file_type ('csv' or 'pdf')
    - user_id
    - bank_name (optional)
    """
    try:
        # Handle API Gateway event
        body = event.get('body', '{}')
        if isinstance(body, str):
            body = json.loads(body)
        
        # Extract headers for user ID
        headers = {k.lower(): v for k, v in (event.get('headers') or {}).items()}
        user_id = body.get('user_id') or headers.get('x-user-id') or 'default_user'
        
        # Get file content and type
        file_content_b64 = body.get('file_content', '')
        file_type = body.get('file_type', 'csv')
        bank_name = body.get('bank_name')
        
        if not file_content_b64:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({
                    'success': False,
                    'error': 'No file content provided'
                })
            }
        
        # Decode file content
        file_content = base64.b64decode(file_content_b64)
        
        # Process statement
        processor = BankStatementProcessor()
        result = processor.process_statement(
            file_content=file_content,
            file_type=file_type,
            user_id=user_id,
            bank_name=bank_name
        )
        
        return {
            'statusCode': 200 if result['success'] else 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps(result, default=str)
        }
        
    except Exception as e:
        print(f"Lambda handler error: {e}")
        import traceback
        traceback.print_exc()
        
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'success': False,
                'error': str(e)
            })
        }
