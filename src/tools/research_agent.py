"""
Research Agent - Autonomous Information Gathering
Performs complex research tasks by searching, analyzing, and synthesizing information.
"""
import logging
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime
import requests
from bs4 import BeautifulSoup
import json

logger = logging.getLogger("research-agent")

class ResearchAgent:
    """Autonomous agent for complex research tasks"""
    
    def __init__(self, web_controller=None):
        self.web = web_controller
        self.search_engines = {
            "google": "https://www.google.com/search?q=",
            "bing": "https://www.bing.com/search?q=",
            "duckduckgo": "https://duckduckgo.com/?q="
        }
    
    async def research(self, topic: str, depth: str = "medium") -> Dict[str, Any]:
        """Conduct research on a topic"""
        logger.info(f"Starting research on: {topic}")
        
        research_plan = self._create_research_plan(topic, depth)
        results = {
            "topic": topic,
            "timestamp": datetime.now().isoformat(),
            "sources": [],
            "findings": [],
            "summary": ""
        }
        
        # Execute research plan
        for step in research_plan["steps"]:
            if step["type"] == "search":
                search_results = await self._multi_search(step["query"])
                results["sources"].extend(search_results)
            elif step["type"] == "extract":
                # Extract information from top results
                for source in results["sources"][:5]:
                    content = await self._extract_content(source["url"])
                    if content:
                        results["findings"].append({
                            "source": source["url"],
                            "content": content[:500]  # First 500 chars
                        })
        
        # Synthesize findings
        results["summary"] = self._synthesize_findings(results["findings"])
        
        logger.info(f"Research complete: {len(results['sources'])} sources, {len(results['findings'])} findings")
        return results
    
    def _create_research_plan(self, topic: str, depth: str) -> Dict[str, Any]:
        """Create a research plan based on topic and depth"""
        plan = {
            "topic": topic,
            "depth": depth,
            "steps": []
        }
        
        if depth == "quick":
            plan["steps"] = [
                {"type": "search", "query": topic}
            ]
        elif depth == "medium":
            plan["steps"] = [
                {"type": "search", "query": topic},
                {"type": "extract", "count": 5}
            ]
        elif depth == "deep":
            # Break down into sub-queries
            plan["steps"] = [
                {"type": "search", "query": topic},
                {"type": "search", "query": f"{topic} overview"},
                {"type": "search", "query": f"{topic} best practices"},
                {"type": "extract", "count": 10}
            ]
        
        return plan
    
    async def _multi_search(self, query: str) -> List[Dict[str, str]]:
        """Search across multiple search engines"""
        results = []
        
        # Google search (simple scraping)
        try:
            google_results = await self._search_google(query)
            results.extend(google_results)
        except Exception as e:
            logger.error(f"Google search error: {e}")
        
        return results
    
    async def _search_google(self, query: str) -> List[Dict[str, str]]:
        """Search Google and extract results"""
        results = []
        
        try:
            url = f"https://www.google.com/search?q={query}"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Extract search results
            for result in soup.find_all('div', class_='g')[:10]:
                try:
                    title_elem = result.find('h3')
                    link_elem = result.find('a')
                    
                    if title_elem and link_elem:
                        title = title_elem.get_text()
                        link = link_elem.get('href')
                        
                        if link and link.startswith('http'):
                            results.append({
                                "title": title,
                                "url": link,
                                "source": "Google"
                            })
                except Exception as e:
                    logger.debug(f"Error parsing result: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"Google search failed: {e}")
        
        return results
    
    async def _extract_content(self, url: str) -> Optional[str]:
        """Extract main content from a URL"""
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            response = requests.get(url, headers=headers, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Get text
            text = soup.get_text()
            
            # Clean up
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks if chunk)
            
            return text
        
        except Exception as e:
            logger.error(f"Content extraction failed for {url}: {e}")
            return None
    
    def _synthesize_findings(self, findings: List[Dict[str, Any]]) -> str:
        """Synthesize research findings into a summary"""
        if not findings:
            return "No findings to synthesize."
        
        # Simple synthesis: combine first sentences from each finding
        summary_parts = []
        for finding in findings[:5]:
            content = finding.get("content", "")
            # Get first sentence
            first_sentence = content.split('.')[0] + '.'
            summary_parts.append(first_sentence)
        
        return " ".join(summary_parts)
    
    async def monitor_topic(self, topic: str, interval_hours: int = 24) -> Dict[str, Any]:
        """Monitor a topic for changes (scheduled research)"""
        logger.info(f"Starting monitoring for: {topic} (every {interval_hours}h)")
        
        # Initial research
        initial_results = await self.research(topic, depth="quick")
        
        # Store baseline
        baseline = {
            "topic": topic,
            "interval_hours": interval_hours,
            "last_check": datetime.now().isoformat(),
            "baseline_sources": len(initial_results["sources"]),
            "monitoring": True
        }
        
        return {
            "status": "monitoring_started",
            "baseline": baseline,
            "initial_results": initial_results
        }
    
    async def compare_prices(self, product: str, sites: List[str] = None) -> Dict[str, Any]:
        """Compare prices across multiple sites"""
        if sites is None:
            sites = ["amazon", "ebay", "walmart"]
        
        logger.info(f"Comparing prices for: {product}")
        
        price_data = {
            "product": product,
            "timestamp": datetime.now().isoformat(),
            "prices": []
        }
        
        for site in sites:
            query = f"{product} site:{site}.com"
            results = await self._search_google(query)
            
            # In a real implementation, would extract prices from results
            # For now, just collect the links
            for result in results[:3]:
                price_data["prices"].append({
                    "site": site,
                    "url": result["url"],
                    "title": result["title"]
                })
        
        return price_data
    
    async def summarize_news(self, topic: str, days: int = 7) -> Dict[str, Any]:
        """Summarize recent news on a topic"""
        logger.info(f"Summarizing news for: {topic} (last {days} days)")
        
        # Search for recent news
        query = f"{topic} news"
        results = await self._search_google(query)
        
        news_summary = {
            "topic": topic,
            "days": days,
            "timestamp": datetime.now().isoformat(),
            "articles": []
        }
        
        for result in results[:10]:
            news_summary["articles"].append({
                "title": result["title"],
                "url": result["url"],
                "source": result.get("source", "Unknown")
            })
        
        return news_summary

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    async def test():
        agent = ResearchAgent()
        results = await agent.research("Python best practices", depth="medium")
        print(f"Research Results: {len(results['sources'])} sources found")
        print(f"Summary: {results['summary'][:200]}...")
    
    asyncio.run(test())
