import requests
import xml.etree.ElementTree as ET
import urllib.parse


def fetch_company_news(company_name):
    """
    Fetches real-time company-specific Indian stock/finance news
    using Google News RSS (no API key required)
    """

    query = f"{company_name} India stock finance results"
    encoded_query = urllib.parse.quote(query)

    url = (
        "https://news.google.com/rss/search?"
        f"q={encoded_query}&hl=en-IN&gl=IN&ceid=IN:en"
    )

    try:
        response = requests.get(url, timeout=5)

        if response.status_code != 200:
            return []

        root = ET.fromstring(response.content)

        news_list = []
        for item in root.findall(".//item"):
            title = item.find("title").text
            link = item.find("link").text
            news_list.append({
                "title": title,
                "link": link
            })

        return news_list

    except Exception:
        return []
