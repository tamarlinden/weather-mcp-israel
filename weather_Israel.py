from mcp.server.fastmcp import FastMCP
from playwright.async_api import async_playwright
import asyncio
import re


# יצירת השרת - ודאי שהשם תואם למה שמוגדר ב-host.py
mcp = FastMCP("IsraelWeather")

# משתנים לשמירת מצב הדפדפן (כמו Static Fields ב-C#)
browser_instance = None
context_instance = None
page_instance = None
playwright_instance = None

async def ensure_browser():
    global browser_instance, page_instance, playwright_instance, context_instance
    if page_instance is None:
        playwright_instance = await async_playwright().start()
        # הפעלה במצב Maximized כדי שהאלמנטים לא יוסתרו
        browser_instance = await playwright_instance.chromium.launch(
            headless=False,
            args=["--start-maximized"]
        )
        context_instance = await browser_instance.new_context(no_viewport=True)
        page_instance = await context_instance.new_page()
    return page_instance

@mcp.tool()
async def open_weather_forecast_israel():
    """
    Opens the weather website and handles the cookie banner.
    """
    page = await ensure_browser()
    await page.goto("https://www.weather2day.co.il/forecast", wait_until="networkidle")
    
    # לחיצה על "מקובל" כדי לפנות את הדרך
    try:
        accept_button = page.get_by_role("button", name="מקובל")
        if await accept_button.is_visible():
            await accept_button.click()
            await asyncio.sleep(1)
    except:
        pass
    return "Website is open and ready for search."

@mcp.tool()
async def enter_weather_forecast_city_israel(city_name: str):
    """
    Types the city name into the search box using the exact ID from the site's HTML.
    """
    page = await ensure_browser()
    # הסלקטור המעודכן לפי התמונה שצירפת
    search_selector = "#city_search_forecast"
    
    try:
        search_field = page.locator(search_selector)
        
        # המתנה שהשדה יהיה מוכן לפעולה
        await search_field.wait_for(state="visible", timeout=10000)
        
        # לחיצה פיזית כדי לוודא פוקוס
        await search_field.click()
        await search_field.clear()
        
        # הקלדה איטית כדי שהאתר יקפיץ את רשימת הערים
        await search_field.press_sequentially(city_name, delay=200)
        
        # לחיצה על Enter כדי לעורר את אירועי המקלדת של האתר
        await page.keyboard.press("Enter")
        
        return f"Successfully typed '{city_name}' into the field {search_selector}."
    except Exception as e:
        return f"Error: Could not find the element {search_selector}. Details: {str(e)}"

@mcp.tool()
async def select_weather_forecast_city_israel():
    """
    Selects the first city from the suggestions using keyboard navigation (ArrowDown + Enter).
    """
    page = await ensure_browser()
    
    # הסלקטור של תיבת החיפוש שזיהינו קודם
    search_selector = "#city_search_forecast"
    
    try:
        search_field = page.locator(search_selector)
        
        # מוודאים שהפוקוס עדיין על תיבת החיפוש
        await search_field.focus()
        
        # המתנה קלה כדי לוודא שהרשימה הנפתחת אכן הופיעה במלואה
        await asyncio.sleep(1)
        
        # סימולציה של לחיצה על חץ למטה - מסמן את העיר הראשונה ברשימה
        await search_field.press("ArrowDown")
        await asyncio.sleep(0.5) # השהיה קלה כמו שאדם אמיתי עושה
        
        # סימולציה של לחיצה על Enter - מבצע את הבחירה ומעביר דף
        await search_field.press("Enter")
        
        # המתנה קריטית לסיום טעינת הדף החדש
        await page.wait_for_load_state("networkidle")
        
        return "City selected successfully using keyboard navigation."
    except Exception as e:
        return f"Selection failed using keyboard. Error: {str(e)}"

import re # לוודא שזה מופיע בראש הקובץ עם שאר הייבואים

@mcp.tool()
async def get_forecast_content():
    """
    Extracts the forecast text from the page and cleans it for the LLM context.
    """
    page = await ensure_browser()
    try:
        # שליפת הטקסט הגולמי מתוך הדף
        raw_content = await page.inner_text("body")
        
        # שלב הניקוי לפי דרישת המטלה ("מנקה אותו מעט או הרבה")
        # החלפת כל רצף של רווחים או ירידות שורה ברווח בודד אחד
        cleaned_content = re.sub(r'\s+', ' ', raw_content).strip()
        
        # החזרת הטקסט הנקי מוגבל באורך
        return f"Weather Forecast Information: {cleaned_content[:1500]}"
    except Exception as e:
        return f"Error reading or cleaning content: {str(e)}"

if __name__ == "__main__":
    mcp.run()