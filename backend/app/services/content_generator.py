import json
import openai
import re
from typing import List, Dict, Optional, Tuple
from ..core.config import settings
from ..models.content import ContentType


class ContentGenerator:
    """SEO-focused content generation service"""
    
    def __init__(self):
        if settings.OPENAI_API_KEY:
            openai.api_key = settings.OPENAI_API_KEY
    
    async def generate_seo_content(
        self,
        content_type: ContentType,
        topic: str,
        keywords: List[str],
        target_audience: Optional[str] = None,
        industry: Optional[str] = None,
        word_count: Optional[int] = None,
        ai_engines: Optional[List[str]] = None
    ) -> Dict:
        """
        Generate SEO-optimized content for AI search engines
        
        Returns:
            Dictionary containing generated content, meta data, and SEO analysis
        """
        
        # Set default word count based on content type
        if not word_count:
            word_count = self._get_default_word_count(content_type)
        
        # Generate content based on type
        content_data = await self._generate_content_by_type(
            content_type, topic, keywords, target_audience, industry, word_count, ai_engines
        )
        
        # Analyze and enhance SEO
        seo_analysis = self._analyze_seo_content(content_data["content"], keywords)
        content_data.update(seo_analysis)
        
        # Generate schema markup if applicable
        if content_type in [ContentType.BLOG_POST, ContentType.FAQ, ContentType.PRODUCT_DESCRIPTION]:
            schema_markup = self._generate_schema_markup(content_type, content_data)
            content_data["schema_markup"] = schema_markup
        
        return content_data
    
    def _get_default_word_count(self, content_type: ContentType) -> int:
        """Get default word count for content type"""
        defaults = {
            ContentType.BLOG_POST: 1500,
            ContentType.FAQ: 800,
            ContentType.PRODUCT_DESCRIPTION: 300,
            ContentType.META_DESCRIPTION: 160,
            ContentType.SOCIAL_MEDIA: 100,
            ContentType.SCHEMA_MARKUP: 0
        }
        return defaults.get(content_type, 500)
    
    async def _generate_content_by_type(
        self,
        content_type: ContentType,
        topic: str,
        keywords: List[str],
        target_audience: Optional[str],
        industry: Optional[str],
        word_count: int,
        ai_engines: Optional[List[str]]
    ) -> Dict:
        """Generate content based on specific type"""
        
        generators = {
            ContentType.BLOG_POST: self._generate_blog_post,
            ContentType.FAQ: self._generate_faq,
            ContentType.PRODUCT_DESCRIPTION: self._generate_product_description,
            ContentType.META_DESCRIPTION: self._generate_meta_description,
            ContentType.SOCIAL_MEDIA: self._generate_social_media,
        }
        
        generator = generators.get(content_type, self._generate_blog_post)
        return await generator(topic, keywords, target_audience, industry, word_count, ai_engines)
    
    async def _generate_blog_post(
        self, topic: str, keywords: List[str], target_audience: str, 
        industry: str, word_count: int, ai_engines: List[str]
    ) -> Dict:
        """Generate SEO-optimized blog post"""
        
        ai_optimization_note = ""
        if ai_engines:
            ai_optimization_note = f"\nOptimize specifically for these AI search engines: {', '.join(ai_engines)}"
        
        system_prompt = f"""
You are an expert SEO content writer specializing in AI-search-optimized content.

Create a comprehensive blog post about "{topic}" that will perform well in AI search results like ChatGPT, Google AI Overview, and Perplexity.

Requirements:
- Target audience: {target_audience or 'General audience'}
- Industry: {industry or 'General'}
- Word count: approximately {word_count} words
- Primary keywords: {', '.join(keywords[:5])}  # Focus on top 5 keywords
- Secondary keywords: {', '.join(keywords[5:10]) if len(keywords) > 5 else 'None'}

AI Search Optimization Guidelines:
1. Use clear, descriptive headings (H1, H2, H3)
2. Include natural question-answer formats
3. Provide comprehensive, factual information
4. Use structured data-friendly formatting
5. Include relevant statistics and examples
6. Write in a way that AI can easily extract and summarize
7. Use semantic keyword variations
{ai_optimization_note}

Structure your response as:
TITLE: [Compelling, SEO-friendly title]
META_TITLE: [60-character optimized title]
META_DESCRIPTION: [150-character description]
CONTENT: [Full blog post content with proper headings]
"""

        try:
            response = await openai.ChatCompletion.acreate(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Write a comprehensive blog post about: {topic}"}
                ],
                max_tokens=3000,
                temperature=0.7
            )
            
            content = response.choices[0].message.content
            return self._parse_blog_post_response(content)
            
        except Exception as e:
            print(f"Error generating blog post: {e}")
            return self._generate_fallback_blog_post(topic, keywords, word_count)
    
    async def _generate_faq(
        self, topic: str, keywords: List[str], target_audience: str,
        industry: str, word_count: int, ai_engines: List[str]
    ) -> Dict:
        """Generate FAQ content optimized for AI search"""
        
        system_prompt = f"""
Create a comprehensive FAQ section about "{topic}" optimized for AI search engines.

Requirements:
- Generate 8-12 frequently asked questions
- Target audience: {target_audience or 'General audience'}
- Industry context: {industry or 'General'}
- Include keywords naturally: {', '.join(keywords)}
- Each answer should be 50-100 words
- Use natural, conversational language
- Structure for easy AI parsing and extraction

Format as:
TITLE: [FAQ section title]
META_DESCRIPTION: [Brief description of FAQ content]
CONTENT: [Q&A pairs in clear format]
"""

        try:
            response = await openai.ChatCompletion.acreate(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Create FAQ content for: {topic}"}
                ],
                max_tokens=2000,
                temperature=0.6
            )
            
            content = response.choices[0].message.content
            return self._parse_faq_response(content)
            
        except Exception as e:
            print(f"Error generating FAQ: {e}")
            return self._generate_fallback_faq(topic, keywords)
    
    async def _generate_product_description(
        self, topic: str, keywords: List[str], target_audience: str,
        industry: str, word_count: int, ai_engines: List[str]
    ) -> Dict:
        """Generate product description optimized for AI search"""
        
        system_prompt = f"""
Write a compelling product description for "{topic}" that will perform well in AI search results.

Requirements:
- Target audience: {target_audience or 'Potential customers'}
- Industry: {industry or 'General'}
- Word count: {word_count} words
- Keywords to include: {', '.join(keywords)}
- Focus on benefits and features
- Include technical specifications if relevant
- Use persuasive but factual language
- Structure for AI extraction and summarization

Format as:
TITLE: [Product name/title]
META_DESCRIPTION: [Brief product summary]
CONTENT: [Full product description]
"""

        try:
            response = await openai.ChatCompletion.acreate(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Create product description for: {topic}"}
                ],
                max_tokens=1000,
                temperature=0.6
            )
            
            content = response.choices[0].message.content
            return self._parse_product_description_response(content)
            
        except Exception as e:
            print(f"Error generating product description: {e}")
            return self._generate_fallback_product_description(topic, keywords)
    
    async def _generate_meta_description(
        self, topic: str, keywords: List[str], target_audience: str,
        industry: str, word_count: int, ai_engines: List[str]
    ) -> Dict:
        """Generate meta description optimized for search"""
        
        system_prompt = f"""
Create an SEO-optimized meta description for "{topic}".

Requirements:
- Exactly 150-160 characters
- Include primary keyword: {keywords[0] if keywords else topic}
- Compelling and click-worthy
- Accurately describes the content
- Target audience: {target_audience or 'General'}

Return only the meta description text.
"""

        try:
            response = await openai.ChatCompletion.acreate(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Create meta description for: {topic}"}
                ],
                max_tokens=100,
                temperature=0.5
            )
            
            meta_description = response.choices[0].message.content.strip()
            
            return {
                "title": topic,
                "meta_title": topic[:60],
                "meta_description": meta_description[:160],
                "content": meta_description
            }
            
        except Exception as e:
            print(f"Error generating meta description: {e}")
            return {
                "title": topic,
                "meta_title": topic[:60],
                "meta_description": f"Learn about {topic}. {keywords[0] if keywords else ''}"[:160],
                "content": f"Comprehensive information about {topic}"
            }
    
    async def _generate_social_media(
        self, topic: str, keywords: List[str], target_audience: str,
        industry: str, word_count: int, ai_engines: List[str]
    ) -> Dict:
        """Generate social media content"""
        
        system_prompt = f"""
Create engaging social media content about "{topic}".

Requirements:
- Platform-appropriate length ({word_count} characters max)
- Include relevant hashtags
- Keywords: {', '.join(keywords[:3])}
- Target audience: {target_audience or 'General'}
- Engaging and shareable
- Include call-to-action

Format as short, engaging posts.
"""

        try:
            response = await openai.ChatCompletion.acreate(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Create social media content for: {topic}"}
                ],
                max_tokens=200,
                temperature=0.7
            )
            
            content = response.choices[0].message.content.strip()
            
            return {
                "title": f"Social Media: {topic}",
                "meta_title": f"Social: {topic}"[:60],
                "meta_description": "Engaging social media content",
                "content": content
            }
            
        except Exception as e:
            print(f"Error generating social media content: {e}")
            return {
                "title": f"Social Media: {topic}",
                "content": f"Check out this amazing content about {topic}! #{keywords[0] if keywords else 'content'}"
            }
    
    def _parse_blog_post_response(self, content: str) -> Dict:
        """Parse AI response for blog post"""
        sections = {}
        current_section = None
        current_content = []
        
        for line in content.split('\n'):
            line = line.strip()
            if line.startswith('TITLE:'):
                sections['title'] = line.replace('TITLE:', '').strip()
            elif line.startswith('META_TITLE:'):
                sections['meta_title'] = line.replace('META_TITLE:', '').strip()
            elif line.startswith('META_DESCRIPTION:'):
                sections['meta_description'] = line.replace('META_DESCRIPTION:', '').strip()
            elif line.startswith('CONTENT:'):
                current_section = 'content'
                current_content = []
            elif current_section == 'content':
                current_content.append(line)
        
        if current_content:
            sections['content'] = '\n'.join(current_content).strip()
        
        # Fallback values
        return {
            'title': sections.get('title', 'Generated Content'),
            'meta_title': sections.get('meta_title', sections.get('title', 'Generated Content')[:60]),
            'meta_description': sections.get('meta_description', 'AI-generated content'),
            'content': sections.get('content', content)
        }
    
    def _parse_faq_response(self, content: str) -> Dict:
        """Parse AI response for FAQ"""
        # Similar parsing logic for FAQ format
        return self._parse_blog_post_response(content)
    
    def _parse_product_description_response(self, content: str) -> Dict:
        """Parse AI response for product description"""
        return self._parse_blog_post_response(content)
    
    def _analyze_seo_content(self, content: str, keywords: List[str]) -> Dict:
        """Analyze content for SEO metrics"""
        word_count = len(content.split())
        
        # Keyword density analysis
        keyword_density = {}
        content_lower = content.lower()
        
        for keyword in keywords[:5]:  # Analyze top 5 keywords
            keyword_lower = keyword.lower()
            count = content_lower.count(keyword_lower)
            density = (count / word_count) * 100 if word_count > 0 else 0
            keyword_density[keyword] = {
                'count': count,
                'density': round(density, 2)
            }
        
        # Overall keyword density (average of main keywords)
        avg_density = sum(kd['density'] for kd in keyword_density.values()) / len(keyword_density) if keyword_density else 0
        
        # SEO score calculation (simple algorithm)
        seo_score = self._calculate_seo_score(content, keywords, word_count)
        
        # Readability score (simplified)
        readability_score = self._calculate_readability_score(content)
        
        return {
            'word_count': word_count,
            'keyword_density': round(avg_density, 2),
            'seo_score': seo_score,
            'readability_score': readability_score,
            'keyword_analysis': keyword_density
        }
    
    def _calculate_seo_score(self, content: str, keywords: List[str], word_count: int) -> float:
        """Calculate SEO score based on various factors"""
        score = 0
        
        # Word count score (ideal range: 1000-2000 words for blog posts)
        if 1000 <= word_count <= 2000:
            score += 25
        elif 500 <= word_count < 1000:
            score += 15
        elif word_count > 2000:
            score += 20
        
        # Keyword presence score
        content_lower = content.lower()
        keyword_score = 0
        for keyword in keywords[:5]:
            if keyword.lower() in content_lower:
                keyword_score += 10
        score += min(keyword_score, 25)
        
        # Heading structure score (check for H1, H2, H3 patterns)
        heading_patterns = ['#', '##', '###', '<h1>', '<h2>', '<h3>']
        if any(pattern in content for pattern in heading_patterns):
            score += 15
        
        # Question format score (good for AI search)
        question_words = ['what', 'how', 'why', 'when', 'where', 'who']
        if any(word in content_lower for word in question_words):
            score += 10
        
        # List format score
        if any(pattern in content for pattern in ['1.', '2.', '•', '-', '*']):
            score += 10
        
        # Length penalty for very short content
        if word_count < 200:
            score -= 15
        
        return min(max(score, 0), 100)  # Ensure score is between 0-100
    
    def _calculate_readability_score(self, content: str) -> float:
        """Calculate readability score (simplified Flesch-Kincaid)"""
        sentences = len(re.split(r'[.!?]+', content))
        words = len(content.split())
        
        if sentences == 0 or words == 0:
            return 0
        
        avg_sentence_length = words / sentences
        
        # Simplified readability score
        if avg_sentence_length <= 15:
            return 90  # Very easy
        elif avg_sentence_length <= 20:
            return 75  # Easy
        elif avg_sentence_length <= 25:
            return 60  # Moderate
        else:
            return 40  # Difficult
    
    def _generate_schema_markup(self, content_type: ContentType, content_data: Dict) -> str:
        """Generate JSON-LD schema markup"""
        
        if content_type == ContentType.BLOG_POST:
            schema = {
                "@context": "https://schema.org",
                "@type": "BlogPosting",
                "headline": content_data.get('title', ''),
                "description": content_data.get('meta_description', ''),
                "articleBody": content_data.get('content', ''),
                "author": {
                    "@type": "Organization",
                    "name": "Your Organization"
                },
                "publisher": {
                    "@type": "Organization", 
                    "name": "Your Organization"
                },
                "datePublished": "2024-01-01",  # Should be actual publish date
                "dateModified": "2024-01-01"
            }
        
        elif content_type == ContentType.FAQ:
            # Extract Q&A pairs for FAQ schema
            schema = {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": []
            }
            
        elif content_type == ContentType.PRODUCT_DESCRIPTION:
            schema = {
                "@context": "https://schema.org",
                "@type": "Product",
                "name": content_data.get('title', ''),
                "description": content_data.get('meta_description', ''),
                "offers": {
                    "@type": "Offer",
                    "availability": "https://schema.org/InStock"
                }
            }
        
        else:
            return ""
        
        return json.dumps(schema, indent=2)
    
    # Fallback methods for when AI generation fails
    def _generate_fallback_blog_post(self, topic: str, keywords: List[str], word_count: int) -> Dict:
        """Generate basic blog post when AI fails"""
        content = f"""
# {topic}

## Introduction
This comprehensive guide covers everything you need to know about {topic}.

## Key Points
- Important aspect of {keywords[0] if keywords else topic}
- Benefits and applications
- Best practices and recommendations

## Conclusion
{topic} is an important topic that requires careful consideration of {keywords[0] if keywords else 'various factors'}.
"""
        
        return {
            'title': topic,
            'meta_title': topic[:60],
            'meta_description': f"Complete guide to {topic}. Learn about {keywords[0] if keywords else 'key concepts'}.",
            'content': content,
            'word_count': len(content.split()),
            'seo_score': 50.0,
            'readability_score': 75.0,
            'keyword_density': 2.0
        }
    
    def _generate_fallback_faq(self, topic: str, keywords: List[str]) -> Dict:
        """Generate basic FAQ when AI fails"""
        content = f"""
## Frequently Asked Questions about {topic}

**Q: What is {topic}?**
A: {topic} is {keywords[0] if keywords else 'an important concept'} that provides significant value.

**Q: How does {topic} work?**
A: {topic} works by implementing best practices and following established guidelines.

**Q: Why is {topic} important?**
A: {topic} is important because it helps achieve better results and improved outcomes.
"""
        
        return {
            'title': f"FAQ: {topic}",
            'meta_title': f"FAQ: {topic}"[:60],
            'meta_description': f"Frequently asked questions about {topic}",
            'content': content
        }
    
    def _generate_fallback_product_description(self, topic: str, keywords: List[str]) -> Dict:
        """Generate basic product description when AI fails"""
        content = f"""
{topic}

High-quality {keywords[0] if keywords else 'product'} designed for optimal performance and reliability. 

Key Features:
- Premium quality construction
- User-friendly design
- Excellent value for money

Perfect for customers looking for {keywords[0] if keywords else 'quality solutions'}.
"""
        
        return {
            'title': topic,
            'meta_title': topic[:60],
            'meta_description': f"High-quality {topic}. {keywords[0] if keywords else 'Premium product'} with excellent features.",
            'content': content
        }