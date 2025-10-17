import asyncio
import json
import re
from typing import List, Dict, Optional, Tuple
from datetime import datetime, date
import httpx
import openai
from ..core.config import settings


class VisibilityTracker:
    """AI Search Visibility Tracking Service"""
    
    def __init__(self):
        if settings.OPENAI_API_KEY:
            openai.api_key = settings.OPENAI_API_KEY
    
    async def track_ai_visibility(
        self,
        brand_name: str,
        keywords: List[str],
        website_url: str,
        ai_engines: List[str] = None
    ) -> Dict:
        """
        Track brand visibility across AI search engines
        
        Args:
            brand_name: Name of the brand to track
            keywords: List of keywords to test
            website_url: Brand's website URL
            ai_engines: List of AI engines to test (defaults to all)
            
        Returns:
            Dictionary with visibility metrics for each engine
        """
        if not ai_engines:
            ai_engines = ["chatgpt", "google_ai_overview", "perplexity"]
        
        results = {}
        
        for engine in ai_engines:
            engine_results = await self._track_engine_visibility(
                engine, brand_name, keywords, website_url
            )
            results[engine] = engine_results
        
        # Calculate overall visibility score
        overall_score = self._calculate_overall_visibility_score(results)
        results["overall_visibility_score"] = overall_score
        
        return results
    
    async def _track_engine_visibility(
        self,
        engine: str,
        brand_name: str,
        keywords: List[str],
        website_url: str
    ) -> Dict:
        """Track visibility for a specific AI engine"""
        
        engine_results = {
            "mentions": 0,
            "total_queries": 0,
            "mention_rate": 0.0,
            "positions": [],
            "contexts": [],
            "sentiment_analysis": {"positive": 0, "neutral": 0, "negative": 0}
        }
        
        # Test each keyword
        for keyword in keywords[:10]:  # Limit to 10 keywords to avoid rate limits
            try:
                query_result = await self._test_keyword_visibility(
                    engine, keyword, brand_name, website_url
                )
                
                engine_results["total_queries"] += 1
                
                if query_result["is_mentioned"]:
                    engine_results["mentions"] += 1
                    engine_results["positions"].append(query_result["position"])
                    engine_results["contexts"].append({
                        "keyword": keyword,
                        "context": query_result["context"],
                        "sentiment": query_result["sentiment"]
                    })
                    
                    # Update sentiment counts
                    sentiment = query_result["sentiment"]
                    if sentiment in engine_results["sentiment_analysis"]:
                        engine_results["sentiment_analysis"][sentiment] += 1
                
                # Add small delay to avoid rate limiting
                await asyncio.sleep(1)
                
            except Exception as e:
                print(f"Error testing keyword '{keyword}' on {engine}: {e}")
                continue
        
        # Calculate mention rate
        if engine_results["total_queries"] > 0:
            engine_results["mention_rate"] = (
                engine_results["mentions"] / engine_results["total_queries"]
            ) * 100
        
        # Calculate average position
        if engine_results["positions"]:
            engine_results["average_position"] = sum(engine_results["positions"]) / len(engine_results["positions"])
        else:
            engine_results["average_position"] = None
        
        return engine_results
    
    async def _test_keyword_visibility(
        self,
        engine: str,
        keyword: str,
        brand_name: str,
        website_url: str
    ) -> Dict:
        """Test if brand is mentioned for a specific keyword on an AI engine"""
        
        # Generate test queries
        test_queries = self._generate_test_queries(keyword, brand_name)
        
        best_result = {
            "is_mentioned": False,
            "position": None,
            "context": "",
            "sentiment": "neutral"
        }
        
        for query in test_queries[:3]:  # Test up to 3 queries per keyword
            try:
                result = await self._simulate_ai_search(engine, query, brand_name, website_url)
                
                if result["is_mentioned"]:
                    # If we find a mention, use the best position
                    if best_result["position"] is None or result["position"] < best_result["position"]:
                        best_result = result
                
            except Exception as e:
                print(f"Error simulating search for '{query}' on {engine}: {e}")
                continue
        
        return best_result
    
    def _generate_test_queries(self, keyword: str, brand_name: str) -> List[str]:
        """Generate test queries for keyword visibility testing"""
        queries = [
            f"What is the best {keyword}?",
            f"How to choose {keyword}?",
            f"Top {keyword} solutions",
            f"{keyword} recommendations",
            f"Best {keyword} for business",
            f"Compare {keyword} options",
            f"{keyword} reviews and ratings"
        ]
        
        return queries
    
    async def _simulate_ai_search(
        self,
        engine: str,
        query: str,
        brand_name: str,
        website_url: str
    ) -> Dict:
        """Simulate AI search and check for brand mentions"""
        
        # Use OpenAI to simulate different AI engine responses
        engine_prompts = {
            "chatgpt": f"As ChatGPT, provide a helpful response to: {query}",
            "google_ai_overview": f"As Google AI Overview, provide a concise, factual response to: {query}",
            "perplexity": f"As Perplexity AI, provide a research-based response with citations to: {query}"
        }
        
        system_prompt = f"""
You are simulating how {engine} would respond to user queries. 
Provide a realistic response that {engine} might give.
Include relevant information and recommendations where appropriate.
If you mention any brands or companies, be factual and balanced.
"""
        
        try:
            response = await openai.ChatCompletion.acreate(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": engine_prompts.get(engine, query)}
                ],
                max_tokens=500,
                temperature=0.7
            )
            
            ai_response = response.choices[0].message.content
            
            # Analyze the response for brand mentions
            return self._analyze_brand_mention(ai_response, brand_name, website_url)
            
        except Exception as e:
            print(f"Error getting AI response: {e}")
            return {
                "is_mentioned": False,
                "position": None,
                "context": "",
                "sentiment": "neutral"
            }
    
    def _analyze_brand_mention(self, response: str, brand_name: str, website_url: str) -> Dict:
        """Analyze AI response for brand mentions"""
        
        response_lower = response.lower()
        brand_lower = brand_name.lower()
        domain = website_url.replace("https://", "").replace("http://", "").replace("www.", "").split("/")[0]
        
        # Check for direct brand mentions
        is_mentioned = (
            brand_lower in response_lower or 
            domain.lower() in response_lower or
            any(word in response_lower for word in brand_name.lower().split())
        )
        
        if not is_mentioned:
            return {
                "is_mentioned": False,
                "position": None,
                "context": "",
                "sentiment": "neutral"
            }
        
        # Find position of mention (approximate)
        sentences = response.split('.')
        position = None
        context = ""
        
        for i, sentence in enumerate(sentences):
            if brand_lower in sentence.lower() or domain.lower() in sentence.lower():
                position = i + 1
                context = sentence.strip()
                break
        
        # Analyze sentiment of the mention
        sentiment = self._analyze_mention_sentiment(context, brand_name)
        
        return {
            "is_mentioned": True,
            "position": position,
            "context": context,
            "sentiment": sentiment
        }
    
    def _analyze_mention_sentiment(self, context: str, brand_name: str) -> str:
        """Analyze sentiment of brand mention"""
        
        context_lower = context.lower()
        
        # Positive indicators
        positive_words = [
            "best", "excellent", "great", "top", "leading", "recommended", 
            "outstanding", "superior", "high-quality", "innovative", "trusted"
        ]
        
        # Negative indicators
        negative_words = [
            "worst", "poor", "bad", "terrible", "avoid", "disappointing",
            "inferior", "low-quality", "problematic", "unreliable"
        ]
        
        positive_score = sum(1 for word in positive_words if word in context_lower)
        negative_score = sum(1 for word in negative_words if word in context_lower)
        
        if positive_score > negative_score:
            return "positive"
        elif negative_score > positive_score:
            return "negative"
        else:
            return "neutral"
    
    def _calculate_overall_visibility_score(self, results: Dict) -> float:
        """Calculate overall visibility score across all engines"""
        
        total_score = 0
        engine_count = 0
        
        for engine, data in results.items():
            if engine == "overall_visibility_score":
                continue
                
            engine_count += 1
            
            # Base score from mention rate
            mention_rate = data.get("mention_rate", 0)
            engine_score = mention_rate
            
            # Bonus for good average position
            avg_position = data.get("average_position")
            if avg_position:
                if avg_position <= 3:
                    engine_score += 20
                elif avg_position <= 5:
                    engine_score += 10
                elif avg_position <= 10:
                    engine_score += 5
            
            # Bonus for positive sentiment
            sentiment = data.get("sentiment_analysis", {})
            positive_ratio = sentiment.get("positive", 0) / max(sum(sentiment.values()), 1)
            engine_score += positive_ratio * 10
            
            total_score += min(engine_score, 100)  # Cap at 100
        
        return total_score / engine_count if engine_count > 0 else 0
    
    async def analyze_competitor_visibility(
        self,
        competitors: List[str],
        keywords: List[str],
        ai_engines: List[str] = None
    ) -> Dict:
        """Analyze competitor visibility across AI search engines"""
        
        if not ai_engines:
            ai_engines = ["chatgpt", "google_ai_overview", "perplexity"]
        
        competitor_results = {}
        
        for competitor in competitors:
            try:
                # Extract domain from competitor URL or use as brand name
                if competitor.startswith("http"):
                    brand_name = competitor.split("//")[1].split("/")[0].replace("www.", "")
                    website_url = competitor
                else:
                    brand_name = competitor
                    website_url = f"https://{competitor}"
                
                results = await self.track_ai_visibility(
                    brand_name, keywords, website_url, ai_engines
                )
                
                competitor_results[competitor] = results
                
                # Add delay between competitor analyses
                await asyncio.sleep(2)
                
            except Exception as e:
                print(f"Error analyzing competitor {competitor}: {e}")
                competitor_results[competitor] = {"error": str(e)}
        
        return competitor_results
    
    def generate_visibility_report(
        self,
        visibility_data: Dict,
        competitor_data: Dict = None
    ) -> Dict:
        """Generate comprehensive visibility report"""
        
        report = {
            "summary": {
                "overall_score": visibility_data.get("overall_visibility_score", 0),
                "total_mentions": 0,
                "total_queries": 0,
                "average_position": None
            },
            "engine_breakdown": {},
            "recommendations": [],
            "competitor_comparison": {}
        }
        
        # Calculate summary metrics
        all_positions = []
        total_mentions = 0
        total_queries = 0
        
        for engine, data in visibility_data.items():
            if engine == "overall_visibility_score":
                continue
                
            report["engine_breakdown"][engine] = {
                "mention_rate": data.get("mention_rate", 0),
                "mentions": data.get("mentions", 0),
                "average_position": data.get("average_position"),
                "sentiment": data.get("sentiment_analysis", {})
            }
            
            total_mentions += data.get("mentions", 0)
            total_queries += data.get("total_queries", 0)
            
            if data.get("positions"):
                all_positions.extend(data["positions"])
        
        report["summary"]["total_mentions"] = total_mentions
        report["summary"]["total_queries"] = total_queries
        
        if all_positions:
            report["summary"]["average_position"] = sum(all_positions) / len(all_positions)
        
        # Generate recommendations
        report["recommendations"] = self._generate_recommendations(visibility_data)
        
        # Add competitor comparison if provided
        if competitor_data:
            report["competitor_comparison"] = self._compare_with_competitors(
                visibility_data, competitor_data
            )
        
        return report
    
    def _generate_recommendations(self, visibility_data: Dict) -> List[str]:
        """Generate actionable recommendations based on visibility data"""
        
        recommendations = []
        overall_score = visibility_data.get("overall_visibility_score", 0)
        
        if overall_score < 30:
            recommendations.append("Low AI visibility detected. Focus on creating more comprehensive, AI-friendly content.")
        
        for engine, data in visibility_data.items():
            if engine == "overall_visibility_score":
                continue
                
            mention_rate = data.get("mention_rate", 0)
            avg_position = data.get("average_position")
            
            if mention_rate < 20:
                recommendations.append(f"Improve {engine} visibility by optimizing content for this platform's preferences.")
            
            if avg_position and avg_position > 5:
                recommendations.append(f"Work on improving ranking position in {engine} responses.")
            
            # Sentiment-based recommendations
            sentiment = data.get("sentiment_analysis", {})
            negative_mentions = sentiment.get("negative", 0)
            total_mentions = sum(sentiment.values())
            
            if total_mentions > 0 and (negative_mentions / total_mentions) > 0.3:
                recommendations.append(f"Address negative sentiment in {engine} mentions through reputation management.")
        
        if not recommendations:
            recommendations.append("Good AI visibility! Continue monitoring and optimizing content regularly.")
        
        return recommendations
    
    def _compare_with_competitors(
        self,
        own_data: Dict,
        competitor_data: Dict
    ) -> Dict:
        """Compare visibility with competitors"""
        
        comparison = {
            "ranking": [],
            "strengths": [],
            "opportunities": []
        }
        
        # Create ranking based on overall visibility scores
        all_scores = [("Your Brand", own_data.get("overall_visibility_score", 0))]
        
        for competitor, data in competitor_data.items():
            if "error" not in data:
                score = data.get("overall_visibility_score", 0)
                all_scores.append((competitor, score))
        
        # Sort by score (descending)
        all_scores.sort(key=lambda x: x[1], reverse=True)
        comparison["ranking"] = all_scores
        
        # Find your position
        your_position = next((i for i, (name, _) in enumerate(all_scores) if name == "Your Brand"), -1)
        
        if your_position == 0:
            comparison["strengths"].append("Leading AI visibility in your market")
        elif your_position <= len(all_scores) // 2:
            comparison["strengths"].append("Above-average AI visibility performance")
        else:
            comparison["opportunities"].append("Significant room for improvement in AI visibility")
        
        return comparison