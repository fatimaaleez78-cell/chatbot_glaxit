import json
import openai
from typing import List, Dict, Optional
from ..core.config import settings
from ..models.prompt import AIEngine


class PromptOptimizer:
    """AI Prompt Optimization Service"""
    
    def __init__(self):
        if settings.OPENAI_API_KEY:
            openai.api_key = settings.OPENAI_API_KEY
    
    async def optimize_prompt_for_engines(
        self,
        base_prompt: str,
        keywords: List[str],
        target_engines: List[AIEngine],
        industry: Optional[str] = None,
        target_audience: Optional[str] = None
    ) -> Dict[AIEngine, List[str]]:
        """
        Generate optimized prompt variants for different AI engines
        
        Args:
            base_prompt: The original prompt to optimize
            keywords: Target keywords to include
            target_engines: List of AI engines to optimize for
            industry: Industry context
            target_audience: Target audience description
            
        Returns:
            Dictionary mapping AI engines to lists of optimized prompts
        """
        optimized_prompts = {}
        
        for engine in target_engines:
            variants = await self._generate_variants_for_engine(
                base_prompt, keywords, engine, industry, target_audience
            )
            optimized_prompts[engine] = variants
            
        return optimized_prompts
    
    async def _generate_variants_for_engine(
        self,
        base_prompt: str,
        keywords: List[str],
        engine: AIEngine,
        industry: Optional[str],
        target_audience: Optional[str]
    ) -> List[str]:
        """Generate prompt variants optimized for specific AI engine"""
        
        # Engine-specific optimization strategies
        optimization_strategies = {
            AIEngine.CHATGPT: {
                "style": "conversational and detailed",
                "structure": "clear step-by-step format",
                "keywords_placement": "naturally integrated throughout",
                "length": "medium to long form",
                "tone": "professional yet approachable"
            },
            AIEngine.GOOGLE_AI_OVERVIEW: {
                "style": "factual and authoritative",
                "structure": "structured with clear headings",
                "keywords_placement": "prominently featured in key positions",
                "length": "concise but comprehensive",
                "tone": "informative and trustworthy"
            },
            AIEngine.PERPLEXITY: {
                "style": "research-focused and citation-friendly",
                "structure": "logical flow with supporting evidence",
                "keywords_placement": "contextually relevant",
                "length": "detailed with supporting data",
                "tone": "academic yet accessible"
            },
            AIEngine.CLAUDE: {
                "style": "thoughtful and nuanced",
                "structure": "well-reasoned arguments",
                "keywords_placement": "semantically integrated",
                "length": "comprehensive analysis",
                "tone": "balanced and analytical"
            }
        }
        
        strategy = optimization_strategies.get(engine, optimization_strategies[AIEngine.CHATGPT])
        
        system_prompt = f"""
You are an expert AI prompt optimizer specializing in {engine.value} optimization.

Your task is to create 5 optimized variants of the given prompt that will perform better in {engine.value} responses.

Optimization Strategy for {engine.value}:
- Style: {strategy['style']}
- Structure: {strategy['structure']}
- Keywords placement: {strategy['keywords_placement']}
- Length: {strategy['length']}
- Tone: {strategy['tone']}

Target Keywords: {', '.join(keywords)}
Industry Context: {industry or 'General'}
Target Audience: {target_audience or 'General audience'}

Guidelines:
1. Each variant should be distinctly different while maintaining the core intent
2. Naturally incorporate the target keywords
3. Optimize for the specific AI engine's response patterns
4. Ensure the prompts are likely to generate comprehensive, helpful responses
5. Consider SEO best practices and AI search visibility

Return exactly 5 variants, each on a new line, numbered 1-5.
"""

        try:
            response = await openai.ChatCompletion.acreate(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Original prompt to optimize: {base_prompt}"}
                ],
                max_tokens=1500,
                temperature=0.7
            )
            
            content = response.choices[0].message.content
            variants = self._parse_variants(content)
            return variants
            
        except Exception as e:
            print(f"Error generating variants for {engine}: {e}")
            # Fallback: return basic variations
            return self._generate_fallback_variants(base_prompt, keywords, strategy)
    
    def _parse_variants(self, content: str) -> List[str]:
        """Parse AI response to extract prompt variants"""
        lines = content.strip().split('\n')
        variants = []
        
        for line in lines:
            line = line.strip()
            # Look for numbered lines (1., 2., etc.)
            if line and (line[0].isdigit() or line.startswith(('1.', '2.', '3.', '4.', '5.'))):
                # Remove numbering
                variant = line.split('.', 1)[-1].strip()
                if variant:
                    variants.append(variant)
        
        # Ensure we have exactly 5 variants
        while len(variants) < 5:
            variants.append(f"Variant {len(variants) + 1}: {variants[0] if variants else 'Optimized prompt'}")
        
        return variants[:5]
    
    def _generate_fallback_variants(
        self, 
        base_prompt: str, 
        keywords: List[str], 
        strategy: Dict
    ) -> List[str]:
        """Generate basic variants when AI service fails"""
        variants = []
        
        # Basic transformation patterns
        transformations = [
            f"How can I {base_prompt.lower()}",
            f"What are the best practices for {base_prompt.lower()}",
            f"Explain {base_prompt.lower()} in detail",
            f"Provide a comprehensive guide on {base_prompt.lower()}",
            f"What should I know about {base_prompt.lower()}"
        ]
        
        for i, transformation in enumerate(transformations):
            # Add keywords naturally
            if keywords and i < len(keywords):
                transformation += f" focusing on {keywords[i]}"
            variants.append(transformation)
        
        return variants
    
    async def analyze_prompt_performance(
        self,
        prompt: str,
        engine: AIEngine,
        test_queries: List[str]
    ) -> Dict:
        """
        Analyze how well a prompt performs for given test queries
        
        Returns performance metrics and suggestions
        """
        performance_data = {
            "overall_score": 0.0,
            "keyword_coverage": 0.0,
            "response_quality": 0.0,
            "seo_friendliness": 0.0,
            "suggestions": []
        }
        
        try:
            # Test the prompt with sample queries
            for query in test_queries[:3]:  # Limit to 3 tests
                test_response = await self._test_prompt_response(prompt, query, engine)
                performance_data = self._update_performance_metrics(
                    performance_data, test_response, query
                )
            
            # Calculate overall score
            performance_data["overall_score"] = (
                performance_data["keyword_coverage"] * 0.3 +
                performance_data["response_quality"] * 0.4 +
                performance_data["seo_friendliness"] * 0.3
            )
            
        except Exception as e:
            print(f"Error analyzing prompt performance: {e}")
            performance_data["suggestions"].append("Unable to analyze performance - check API connectivity")
        
        return performance_data
    
    async def _test_prompt_response(self, prompt: str, query: str, engine: AIEngine) -> str:
        """Test how an AI engine responds to the prompt"""
        try:
            response = await openai.ChatCompletion.acreate(
                model="gpt-3.5-turbo",  # Use cheaper model for testing
                messages=[
                    {"role": "user", "content": f"{prompt}\n\nQuery: {query}"}
                ],
                max_tokens=500,
                temperature=0.5
            )
            return response.choices[0].message.content
        except:
            return "Test response unavailable"
    
    def _update_performance_metrics(
        self, 
        performance_data: Dict, 
        response: str, 
        query: str
    ) -> Dict:
        """Update performance metrics based on test response"""
        # Simple scoring algorithm - can be enhanced with ML models
        
        # Keyword coverage (basic check)
        query_words = query.lower().split()
        response_lower = response.lower()
        coverage = sum(1 for word in query_words if word in response_lower) / len(query_words)
        performance_data["keyword_coverage"] = max(performance_data["keyword_coverage"], coverage * 100)
        
        # Response quality (length and structure)
        quality_score = min(len(response) / 200, 1.0) * 100  # Normalize to 0-100
        performance_data["response_quality"] = max(performance_data["response_quality"], quality_score)
        
        # SEO friendliness (basic checks)
        seo_indicators = ["how", "what", "why", "best", "guide", "tips", "benefits"]
        seo_score = sum(1 for indicator in seo_indicators if indicator in response_lower) / len(seo_indicators) * 100
        performance_data["seo_friendliness"] = max(performance_data["seo_friendliness"], seo_score)
        
        return performance_data