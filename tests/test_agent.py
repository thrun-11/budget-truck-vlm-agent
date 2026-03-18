import pytest
from app.agent.browser_use import BrowserManager


@pytest.mark.asyncio
async def test_browser_manager_start():
    """Test browser manager can start and navigate."""
    browser = BrowserManager(headless=True)
    await browser.start()

    try:
        await browser.navigate("https://www.budgettruck.com/")
        content = await browser.get_page_content()
        assert "Budget" in content
    finally:
        await browser.close()
