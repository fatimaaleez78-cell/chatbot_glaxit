import asyncio
import json
import httpx
from typing import Dict, List, Optional
from ..core.config import settings


class SEOAnalyzer:
    """SEO Analysis and External API Integration Service"""
    
    def __init__(self):
        self.google_api_key = settings.GOOGLE_API_KEY
        self.semrush_api_key = settings.SEMRUSH_API_KEY
        self.ahrefs_api_key = settings.AHREFS_API_KEY
    
    async def analyze_website_seo(self, url: str, keywords: List[str]) -> Dict:
        """
        Comprehensive SEO analysis of a website
        
        Args:
            url: Website URL to analyze
            keywords: List of target keywords
            
        Returns:
            Dictionary containing SEO analysis results
        """
        results = {
            "url": url,
            "overall_score": 0.0,
            "technical_seo": {},
            "content_analysis": {},
            "keyword_rankings": {},
            "backlink_profile": {},
            "recommendations": []
        }
        
        # Run multiple analyses in parallel
        tasks = [
            self._analyze_technical_seo(url),
            self._analyze_content_quality(url, keywords),
            self._get_keyword_rankings(url, keywords),
            self._analyze_backlinks(url)
        ]
        
        try:
            technical, content, rankings, backlinks = await asyncio.gather(*tasks, return_exceptions=True)
            
            if not isinstance(technical, Exception):
                results["technical_seo"] = technical
            if not isinstance(content, Exception):
                results["content_analysis"] = content
            if not isinstance(rankings, Exception):
                results["keyword_rankings"] = rankings
            if not isinstance(backlinks, Exception):
                results["backlink_profile"] = backlinks
            
            # Calculate overall score
            results["overall_score"] = self._calculate_overall_seo_score(results)
            
            # Generate recommendations
            results["recommendations"] = self._generate_seo_recommendations(results)
            
        except Exception as e:
            print(f"Error in SEO analysis: {e}")
            results["error"] = str(e)
        
        return results
    
    async def _analyze_technical_seo(self, url: str) -> Dict:
        """Analyze technical SEO factors"""
        analysis = {
            "page_speed": {"score": 0, "metrics": {}},
            "mobile_friendly": False,
            "https_enabled": url.startswith("https://"),
            "meta_tags": {},
            "structured_data": {},
            "crawlability": {}
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url)
                
                # Basic checks
                analysis["status_code"] = response.status_code
                analysis["response_time"] = response.elapsed.total_seconds()
                
                if response.status_code == 200:
                    html_content = response.text
                    analysis["meta_tags"] = self._extract_meta_tags(html_content)
                    analysis["structured_data"] = self._extract_structured_data(html_content)
                    analysis["page_size"] = len(html_content)
                    
                    # Check for mobile viewport
                    analysis["mobile_friendly"] = 'viewport' in html_content.lower()
                    
        except Exception as e:
            analysis["error"] = str(e)
        
        return analysis
    
    async def _analyze_content_quality(self, url: str, keywords: List[str]) -> Dict:
        """Analyze content quality and keyword optimization"""
        analysis = {
            "word_count": 0,
            "keyword_density": {},
            "readability_score": 0,
            "content_structure": {},
            "semantic_analysis": {}
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url)
                
                if response.status_code == 200:
                    html_content = response.text
                    text_content = self._extract_text_content(html_content)
                    
                    # Basic content metrics
                    words = text_content.split()
                    analysis["word_count"] = len(words)
                    
                    # Keyword density analysis
                    for keyword in keywords[:10]:  # Limit to 10 keywords
                        count = text_content.lower().count(keyword.lower())
                        density = (count / len(words)) * 100 if words else 0
                        analysis["keyword_density"][keyword] = {
                            "count": count,
                            "density": round(density, 2)
                        }
                    
                    # Content structure analysis
                    analysis["content_structure"] = self._analyze_content_structure(html_content)
                    
                    # Simple readability score
                    analysis["readability_score"] = self._calculate_readability_score(text_content)
                    
        except Exception as e:
            analysis["error"] = str(e)
        
        return analysis
    
    async def _get_keyword_rankings(self, url: str, keywords: List[str]) -> Dict:
        """Get keyword rankings from external APIs"""
        rankings = {
            "google_rankings": {},
            "average_position": 0,
            "ranking_keywords": 0,
            "visibility_index": 0
        }
        
        # Mock implementation - replace with actual API calls
        try:
            if self.semrush_api_key and self.semrush_api_key != "your_semrush_api_key":
                rankings = await self._get_semrush_rankings(url, keywords)
            else:
                # Fallback: simulate rankings
                for keyword in keywords[:5]:
                    rankings["google_rankings"][keyword] = {
                        "position": 15,  # Mock position
                        "search_volume": 1000,
                        "difficulty": 65
                    }
                rankings["average_position"] = 15
                rankings["ranking_keywords"] = len(keywords)
                
        except Exception as e:
            rankings["error"] = str(e)
        
        return rankings
    
    async def _analyze_backlinks(self, url: str) -> Dict:
        """Analyze backlink profile"""
        backlinks = {
            "total_backlinks": 0,
            "referring_domains": 0,
            "domain_authority": 0,
            "top_referring_domains": [],
            "anchor_text_distribution": {}
        }
        
        # Mock implementation - replace with actual API calls
        try:
            if self.ahrefs_api_key and self.ahrefs_api_key != "your_ahrefs_api_key":
                backlinks = await self._get_ahrefs_backlinks(url)
            else:
                # Fallback: simulate backlink data
                backlinks = {
                    "total_backlinks": 150,
                    "referring_domains": 45,
                    "domain_authority": 35,
                    "top_referring_domains": [
                        {"domain": "example1.com", "authority": 65},
                        {"domain": "example2.com", "authority": 58}
                    ],
                    "anchor_text_distribution": {
                        "branded": 40,
                        "exact_match": 15,
                        "partial_match": 25,
                        "generic": 20
                    }
                }
                
        except Exception as e:
            backlinks["error"] = str(e)
        
        return backlinks
    
    async def _get_semrush_rankings(self, url: str, keywords: List[str]) -> Dict:
        """Get rankings from SEMrush API"""
        # This would be the actual SEMrush API implementation
        # For now, return mock data
        return {
            "google_rankings": {},
            "average_position": 0,
            "ranking_keywords": 0,
            "visibility_index": 0
        }
    
    async def _get_ahrefs_backlinks(self, url: str) -> Dict:
        """Get backlink data from Ahrefs API"""
        # This would be the actual Ahrefs API implementation
        # For now, return mock data
        return {
            "total_backlinks": 0,
            "referring_domains": 0,
            "domain_authority": 0,
            "top_referring_domains": [],
            "anchor_text_distribution": {}
        }
    
    def _extract_meta_tags(self, html_content: str) -> Dict:
        """Extract meta tags from HTML"""
        import re
        
        meta_tags = {}
        
        # Extract title
        title_match = re.search(r'<title[^>]*>(.*?)</title>', html_content, re.IGNORECASE | re.DOTALL)
        if title_match:
            meta_tags["title"] = title_match.group(1).strip()
        
        # Extract meta description
        desc_match = re.search(r'<meta[^>]*name=["\']description["\'][^>]*content=["\']([^"\']*)["\']', html_content, re.IGNORECASE)
        if desc_match:
            meta_tags["description"] = desc_match.group(1)
        
        # Extract meta keywords
        keywords_match = re.search(r'<meta[^>]*name=["\']keywords["\'][^>]*content=["\']([^"\']*)["\']', html_content, re.IGNORECASE)
        if keywords_match:
            meta_tags["keywords"] = keywords_match.group(1)
        
        return meta_tags
    
    def _extract_structured_data(self, html_content: str) -> Dict:
        """Extract structured data from HTML"""
        import re
        
        structured_data = {"json_ld": [], "microdata": False, "rdfa": False}
        
        # Look for JSON-LD
        json_ld_matches = re.findall(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', html_content, re.IGNORECASE | re.DOTALL)
        for match in json_ld_matches:
            try:
                data = json.loads(match.strip())
                structured_data["json_ld"].append(data)
            except:
                pass
        
        # Check for microdata
        if 'itemscope' in html_content.lower():
            structured_data["microdata"] = True
        
        # Check for RDFa
        if 'typeof=' in html_content.lower() or 'property=' in html_content.lower():
            structured_data["rdfa"] = True
        
        return structured_data
    
    def _extract_text_content(self, html_content: str) -> str:
        """Extract text content from HTML"""
        import re
        
        # Remove script and style elements
        html_content = re.sub(r'<script[^>]*>.*?</script>', '', html_content, flags=re.IGNORECASE | re.DOTALL)
        html_content = re.sub(r'<style[^>]*>.*?</style>', '', html_content, flags=re.IGNORECASE | re.DOTALL)
        
        # Remove HTML tags
        text_content = re.sub(r'<[^>]+>', ' ', html_content)
        
        # Clean up whitespace
        text_content = re.sub(r'\s+', ' ', text_content).strip()
        
        return text_content
    
    def _analyze_content_structure(self, html_content: str) -> Dict:
        """Analyze HTML content structure"""
        import re
        
        structure = {
            "h1_count": len(re.findall(r'<h1[^>]*>', html_content, re.IGNORECASE)),
            "h2_count": len(re.findall(r'<h2[^>]*>', html_content, re.IGNORECASE)),
            "h3_count": len(re.findall(r'<h3[^>]*>', html_content, re.IGNORECASE)),
            "image_count": len(re.findall(r'<img[^>]*>', html_content, re.IGNORECASE)),
            "internal_links": len(re.findall(r'<a[^>]*href=["\'][^"\']*["\']', html_content, re.IGNORECASE)),
            "has_nav": '<nav' in html_content.lower(),
            "has_footer": '<footer' in html_content.lower(),
            "has_header": '<header' in html_content.lower()
        }
        
        return structure
    
    def _calculate_readability_score(self, text: str) -> float:
        """Calculate simple readability score"""
        if not text:
            return 0
        
        sentences = len([s for s in text.split('.') if s.strip()])
        words = len(text.split())
        
        if sentences == 0:
            return 0
        
        avg_sentence_length = words / sentences
        
        # Simple readability score (higher is better)
        if avg_sentence_length <= 15:
            return 90
        elif avg_sentence_length <= 20:
            return 75
        elif avg_sentence_length <= 25:
            return 60
        else:
            return 40
    
    def _calculate_overall_seo_score(self, results: Dict) -> float:
        """Calculate overall SEO score from analysis results"""
        score = 0
        factors = 0
        
        # Technical SEO score (25%)
        technical = results.get("technical_seo", {})
        if technical and not technical.get("error"):
            tech_score = 0
            if technical.get("https_enabled"):
                tech_score += 25
            if technical.get("mobile_friendly"):
                tech_score += 25
            if technical.get("status_code") == 200:
                tech_score += 25
            if technical.get("response_time", 5) < 3:
                tech_score += 25
            
            score += tech_score * 0.25
            factors += 1
        
        # Content analysis score (35%)
        content = results.get("content_analysis", {})
        if content and not content.get("error"):
            content_score = 0
            word_count = content.get("word_count", 0)
            if 300 <= word_count <= 2000:
                content_score += 30
            elif word_count > 2000:
                content_score += 25
            elif word_count > 100:
                content_score += 15
            
            readability = content.get("readability_score", 0)
            content_score += min(readability * 0.7, 70)
            
            score += content_score * 0.35
            factors += 1
        
        # Keyword rankings score (25%)
        rankings = results.get("keyword_rankings", {})
        if rankings and not rankings.get("error"):
            avg_position = rankings.get("average_position", 100)
            if avg_position <= 10:
                ranking_score = 100 - (avg_position * 5)
            elif avg_position <= 50:
                ranking_score = 50 - ((avg_position - 10) * 1.25)
            else:
                ranking_score = 0
            
            score += max(ranking_score, 0) * 0.25
            factors += 1
        
        # Backlinks score (15%)
        backlinks = results.get("backlink_profile", {})
        if backlinks and not backlinks.get("error"):
            referring_domains = backlinks.get("referring_domains", 0)
            domain_authority = backlinks.get("domain_authority", 0)
            
            backlink_score = min(referring_domains * 2, 50) + min(domain_authority, 50)
            score += backlink_score * 0.15
            factors += 1
        
        return score / factors if factors > 0 else 0
    
    def _generate_seo_recommendations(self, results: Dict) -> List[str]:
        """Generate actionable SEO recommendations"""
        recommendations = []
        
        # Technical SEO recommendations
        technical = results.get("technical_seo", {})
        if technical:
            if not technical.get("https_enabled"):
                recommendations.append("Enable HTTPS for better security and SEO")
            if not technical.get("mobile_friendly"):
                recommendations.append("Implement responsive design for mobile optimization")
            if technical.get("response_time", 0) > 3:
                recommendations.append("Improve page load speed (currently > 3 seconds)")
        
        # Content recommendations
        content = results.get("content_analysis", {})
        if content:
            word_count = content.get("word_count", 0)
            if word_count < 300:
                recommendations.append("Increase content length to at least 300 words")
            elif word_count > 3000:
                recommendations.append("Consider breaking up long content into multiple pages")
            
            readability = content.get("readability_score", 0)
            if readability < 60:
                recommendations.append("Improve content readability with shorter sentences")
        
        # Keyword recommendations
        rankings = results.get("keyword_rankings", {})
        if rankings:
            avg_position = rankings.get("average_position", 0)
            if avg_position > 20:
                recommendations.append("Focus on improving keyword rankings through better content optimization")
        
        # Backlink recommendations
        backlinks = results.get("backlink_profile", {})
        if backlinks:
            referring_domains = backlinks.get("referring_domains", 0)
            if referring_domains < 10:
                recommendations.append("Build more high-quality backlinks from authoritative domains")
        
        if not recommendations:
            recommendations.append("Great job! Your SEO looks good. Keep monitoring and optimizing regularly.")
        
        return recommendations