import asyncio
import logging
from typing import Optional
from playwright.async_api import async_playwright, Page, Browser, BrowserContext
from app.agent.llm_factory import get_llm

logger = logging.getLogger(__name__)


class BrowserManager:
    """Manages headless browser for VLM agent."""

    def __init__(self, headless: bool = True):
        self.headless = headless
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None

    async def start(self):
        """Start the browser."""
        logger.info("Starting headless browser...")
        playwright = await async_playwright().start()
        self.browser = await playwright.chromium.launch(headless=self.headless)
        self.context = await self.browser.new_context(
            viewport={"width": 1920, "height": 1080}
        )
        self.page = await self.context.new_page()
        logger.info("Browser started successfully")

    async def navigate(self, url: str):
        """Navigate to a URL."""
        logger.info(f"Navigating to: {url}")
        await self.page.goto(url, wait_until="domcontentloaded")
        await asyncio.sleep(2)  # Allow page to stabilize
        logger.info("Navigation complete")

    async def take_screenshot(self) -> bytes:
        """Take a screenshot of the current page."""
        return await self.page.screenshot(full_page=True)

    async def get_page_content(self) -> str:
        """Get the current page content."""
        return await self.page.content()

    async def click_element(self, description: str):
        """Click an element using AI-guided selection."""
        logger.info(f"Looking for element to click: '{description}'")
        llm = get_llm(temperature=0)

        content = await self.get_page_content()

        prompt = f"""Given this webpage HTML content, identify the CSS selector for: {description}

HTML Content (first 5000 chars):
{content[:5000]}

Respond ONLY with the CSS selector or XPath. Nothing else."""

        logger.debug("Sending HTML to LLM for selector extraction...")
        response = await llm.ainvoke(prompt)
        selector = response.content.strip()

        # Remove any markdown code block markers
        selector = selector.replace("```css", "").replace("```", "").strip()
        logger.info(f"LLM identified selector: {selector}")

        await self.page.click(selector)
        await asyncio.sleep(1)
        logger.info(f"Successfully clicked: {description}")

    async def fill_field(self, description: str, value: str):
        """Fill a form field using AI-guided selection."""
        logger.info(f"Filling field: '{description}' with value: '{value}'")
        llm = get_llm(temperature=0)

        content = await self.get_page_content()

        prompt = f"""Given this webpage HTML content, identify the CSS selector for the input field: {description}

HTML Content (first 5000 chars):
{content[:5000]}

Respond ONLY with the CSS selector or XPath. Nothing else."""

        logger.debug("Sending HTML to LLM for selector extraction...")
        response = await llm.ainvoke(prompt)
        selector = response.content.strip()
        selector = selector.replace("```css", "").replace("```", "").strip()
        logger.info(f"LLM identified selector: {selector}")

        await self.page.fill(selector, value)
        await asyncio.sleep(0.5)
        logger.info(f"Successfully filled field: {description}")

    async def select_option(self, description: str, value: str):
        """Select an option in a dropdown using AI-guided selection."""
        logger.info(f"Selecting option '{value}' in dropdown: '{description}'")
        llm = get_llm(temperature=0)

        content = await self.get_page_content()

        prompt = f"""Given this webpage HTML content, identify the CSS selector for the dropdown: {description}

HTML Content (first 5000 chars):
{content[:5000]}

Respond ONLY with the CSS selector or XPath. Nothing else."""

        logger.debug("Sending HTML to LLM for selector extraction...")
        response = await llm.ainvoke(prompt)
        selector = response.content.strip()
        selector = selector.replace("```css", "").replace("```", "").strip()
        logger.info(f"LLM identified selector: {selector}")

        await self.page.select_option(selector, value)
        await asyncio.sleep(0.5)
        logger.info(f"Successfully selected option: {description} = {value}")

    async def extract_text(self, description: str) -> str:
        """Extract text from an element using AI-guided selection."""
        logger.info(f"Extracting text from: '{description}'")
        llm = get_llm(temperature=0)

        content = await self.get_page_content()

        prompt = f"""Given this webpage HTML content, identify the CSS selector to extract: {description}

HTML Content (first 5000 chars):
{content[:5000]}

Respond ONLY with the CSS selector or XPath. Nothing else."""

        logger.debug("Sending HTML to LLM for selector extraction...")
        response = await llm.ainvoke(prompt)
        selector = response.content.strip()
        selector = selector.replace("```css", "").replace("```", "").strip()
        logger.info(f"LLM identified selector: {selector}")

        element = await self.page.query_selector(selector)
        if element:
            text = await element.inner_text()
            logger.info(f"Extracted text: {text[:100]}...")
            return text
        logger.warning(f"Element not found: {description}")
        return ""

    async def close(self):
        """Close the browser."""
        if self.browser:
            logger.info("Closing browser...")
            await self.browser.close()
            logger.info("Browser closed")
