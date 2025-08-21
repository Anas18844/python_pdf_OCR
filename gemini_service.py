"""
Gemini AI Service for Business Data Analysis
Provides AI-powered analysis of extracted text to match Excel processor format.
"""

import os
import re
import json
import time
import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import google.generativeai as genai
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

class GeminiAnalysisService:
    """Service for analyzing extracted text using Gemini AI."""
    
    def __init__(self):
        """Initialize Gemini AI service."""
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.model_name = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
        self.temperature = float(os.getenv("GEMINI_TEMPERATURE", 0.3))
        self.max_tokens = int(os.getenv("GEMINI_MAX_TOKENS", 2048))
        self.timeout = int(os.getenv("AI_TIMEOUT", 30))
        self.retry_attempts = int(os.getenv("AI_RETRY_ATTEMPTS", 3))
        
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            raise ValueError("GEMINI_API_KEY environment variable not set or using placeholder value")
        
        # Configure Gemini
        genai.configure(api_key=self.api_key)
        
        # Initialize model
        self.model = genai.GenerativeModel(
            model_name=self.model_name,
            generation_config=genai.types.GenerationConfig(
                temperature=self.temperature,
                max_output_tokens=self.max_tokens,
            )
        )
        
        logger.info(f"Initialized Gemini AI service with model: {self.model_name}")
    
    def _create_business_analysis_prompt(self, text: str) -> str:
        """Create a comprehensive business analysis prompt."""
        return f"""
You are a business data analyst. Analyze the following extracted text and provide business insights in JSON format.

EXTRACTED TEXT:
{text}

ANALYSIS REQUIREMENTS:
1. Extract all monetary values and calculate total revenue
2. Count completed deals, transactions, or sales
3. Calculate average order value (AOV) if possible
4. Identify key business insights
5. Count data rows/records processed
6. Provide actionable recommendations

RESPONSE FORMAT (must be valid JSON):
{{
  "total_revenue": <number or 0>,
  "deals_won": <number or 0>,
  "aov": <number or 0>,
  "rows_processed": <number>,
  "insights": [
    "insight 1",
    "insight 2",
    "insight 3"
  ],
  "recommendations": [
    "recommendation 1",
    "recommendation 2"
  ],
  "data_quality": "high/medium/low",
  "confidence_score": <0.0 to 1.0>,
  "analysis_summary": "Brief summary of findings"
}}

EXTRACTION RULES:
- Look for currency symbols ($, €, £, etc.) and numbers
- Identify sales, orders, transactions, deals
- Calculate totals and averages where possible
- If no financial data found, set values to 0
- Count meaningful data rows (not headers or empty lines)
- Focus on actionable business insights
- Be specific and data-driven in insights

Respond with ONLY the JSON object, no additional text.
"""

    def _extract_financial_data(self, text: str) -> Dict[str, Any]:
        """Extract financial data using regex patterns as fallback."""
        # Monetary value patterns
        money_patterns = [
            r'\$[\d,]+\.?\d*',  # $1,234.56
            r'€[\d,]+\.?\d*',   # €1,234.56
            r'£[\d,]+\.?\d*',   # £1,234.56
            r'[\d,]+\.?\d*\s*(?:USD|EUR|GBP|dollars?|euros?|pounds?)',
            r'(?:revenue|sales|income|total|amount):\s*[\$€£]?[\d,]+\.?\d*',
        ]
        
        amounts = []
        for pattern in money_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                # Clean and convert to float
                cleaned = re.sub(r'[^\d.]', '', match)
                if cleaned and '.' in cleaned:
                    try:
                        amounts.append(float(cleaned))
                    except ValueError:
                        continue
                elif cleaned:
                    try:
                        amounts.append(float(cleaned))
                    except ValueError:
                        continue
        
        # Deal counting patterns
        deal_patterns = [
            r'deal[s]?\s*(?:closed|won|completed|signed)',
            r'transaction[s]?\s*(?:completed|processed|successful)',
            r'sale[s]?\s*(?:made|completed|closed)',
            r'order[s]?\s*(?:placed|completed|fulfilled)',
        ]
        
        deals_count = 0
        for pattern in deal_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            deals_count += len(matches)
        
        # Count data rows (lines with meaningful content)
        lines = text.split('\n')
        meaningful_lines = [line for line in lines if line.strip() and not line.strip().startswith('#')]
        rows_processed = len(meaningful_lines)
        
        total_revenue = sum(amounts) if amounts else 0
        aov = total_revenue / deals_count if deals_count > 0 else 0
        
        return {
            'total_revenue': total_revenue,
            'deals_won': deals_count,
            'aov': round(aov, 2),
            'rows_processed': rows_processed,
            'amounts_found': amounts,
            'confidence_score': 0.7 if amounts or deals_count > 0 else 0.3
        }

    def _parse_ai_response(self, response_text: str) -> Dict[str, Any]:
        """Parse AI response and ensure proper format."""
        try:
            # Clean response text
            clean_text = response_text.strip()
            if clean_text.startswith('```json'):
                clean_text = clean_text[7:]
            if clean_text.endswith('```'):
                clean_text = clean_text[:-3]
            clean_text = clean_text.strip()
            
            # Parse JSON
            parsed = json.loads(clean_text)
            
            # Validate and set defaults
            result = {
                'total_revenue': float(parsed.get('total_revenue', 0)),
                'deals_won': int(parsed.get('deals_won', 0)),
                'aov': float(parsed.get('aov', 0)),
                'rows_processed': int(parsed.get('rows_processed', 0)),
                'insights': parsed.get('insights', []),
                'recommendations': parsed.get('recommendations', []),
                'data_quality': parsed.get('data_quality', 'medium'),
                'confidence_score': float(parsed.get('confidence_score', 0.5)),
                'analysis_summary': parsed.get('analysis_summary', 'No summary provided')
            }
            
            return result
            
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            logger.error(f"Failed to parse AI response: {e}")
            logger.debug(f"Raw response: {response_text}")
            return None

    def analyze_text(self, text: str, run_id: str = None) -> Dict[str, Any]:
        """
        Analyze extracted text and return business metrics.
        
        Args:
            text: The extracted text to analyze
            run_id: Optional run ID for tracking
            
        Returns:
            Dictionary with analysis results matching Excel processor format
        """
        start_time = time.time()
        
        if not text or not text.strip():
            return {
                'success': False,
                'error': 'No text provided for analysis',
                'processing_time': 0,
                'run_id': run_id
            }
        
        # Generate run_id if not provided
        if not run_id:
            run_id = f"ai-analysis-{int(time.time())}"
        
        logger.info(f"Starting AI analysis for run_id: {run_id}")
        
        # Try AI analysis with retries
        ai_result = None
        for attempt in range(self.retry_attempts):
            try:
                logger.info(f"AI analysis attempt {attempt + 1}/{self.retry_attempts}")
                
                prompt = self._create_business_analysis_prompt(text)
                response = self.model.generate_content(prompt)
                
                if response and response.text:
                    ai_result = self._parse_ai_response(response.text)
                    if ai_result:
                        logger.info("AI analysis successful")
                        break
                    else:
                        logger.warning("Failed to parse AI response, retrying...")
                else:
                    logger.warning("Empty AI response, retrying...")
                    
            except Exception as e:
                logger.error(f"AI analysis attempt {attempt + 1} failed: {e}")
                if attempt == self.retry_attempts - 1:
                    logger.error("All AI analysis attempts failed")
                else:
                    time.sleep(1)  # Brief pause before retry
        
        # Fallback to regex extraction if AI fails
        if not ai_result:
            logger.info("Using fallback regex extraction")
            fallback_data = self._extract_financial_data(text)
            ai_result = {
                'total_revenue': fallback_data['total_revenue'],
                'deals_won': fallback_data['deals_won'],
                'aov': fallback_data['aov'],
                'rows_processed': fallback_data['rows_processed'],
                'insights': [
                    f"Extracted {len(fallback_data['amounts_found'])} monetary values" if fallback_data['amounts_found'] else "No monetary values found",
                    f"Detected {fallback_data['deals_won']} potential deals/transactions" if fallback_data['deals_won'] else "No deals detected",
                    "Analysis performed using pattern matching (AI analysis unavailable)"
                ],
                'recommendations': [
                    "Review data quality for better AI analysis",
                    "Ensure clear formatting for financial data"
                ],
                'data_quality': 'low',
                'confidence_score': fallback_data['confidence_score'],
                'analysis_summary': 'Fallback analysis using pattern matching'
            }
        
        processing_time = time.time() - start_time
        
        # Format response to match Excel processor structure
        result = {
            'success': True,
            'metrics': {
                'total_revenue': ai_result['total_revenue'],
                'deals_won': ai_result['deals_won'],
                'aov': ai_result['aov']
            },
            'meta': {
                'insights': ai_result['insights'][:5],  # Limit to 5 insights
                'recommendations': ai_result.get('recommendations', []),
                'data_quality': ai_result['data_quality'],
                'confidence_score': ai_result['confidence_score'],
                'analysis_summary': ai_result['analysis_summary']
            },
            'rows': ai_result['rows_processed'],
            'processing_time': f"{processing_time:.2f}s",
            'run_id': run_id,
            'ai_model': self.model_name,
            'analyzed_at': datetime.now().isoformat()
        }
        
        logger.info(f"Analysis completed for run_id {run_id} in {processing_time:.2f}s")
        
        return result
    
    def health_check(self) -> Dict[str, Any]:
        """Check if Gemini AI service is working."""
        try:
            # Simple test with minimal text
            test_response = self.model.generate_content("Respond with 'OK' if you can process this.")
            
            if test_response and test_response.text:
                return {
                    'status': 'healthy',
                    'model': self.model_name,
                    'response_received': True,
                    'test_response': test_response.text.strip()[:50]
                }
            else:
                return {
                    'status': 'unhealthy',
                    'model': self.model_name,
                    'response_received': False,
                    'error': 'No response from AI model'
                }
                
        except Exception as e:
            return {
                'status': 'unhealthy',
                'model': self.model_name,
                'error': str(e)
            }

# Singleton instance
_gemini_service = None

def get_gemini_service() -> GeminiAnalysisService:
    """Get singleton Gemini service instance."""
    global _gemini_service
    if _gemini_service is None:
        _gemini_service = GeminiAnalysisService()
    return _gemini_service