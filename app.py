import streamlit as st
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import unicodedata
import pandas as pd
from datetime import datetime

# Biến cache
data_cache = []

# === Xử lý chuỗi không dấu ===
def remove_accents(text):
    return ''.join(c for c in unicodedata.normalize('NFD', text)
                   if unicodedata.category(c) != 'Mn')

# === Tạo tên file tự động ===
def generate_filename(prefix, ext):
    today = datetime.today().strftime("%Y-%m-%d_%H-%M-%S")
    return f"{prefix}_{today}.{ext}"

# === Trích xuất link từ web ===
def scrape_links(url):
    try:
        response = requests.get(url, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')
        links = soup.find_all('a', href=True)

        results = []
        for link in links:
            href = link['href']
            text = link.get_text(strip=True)
            if href.startswith('/'):
                href = urljoin(url, href)
            if href.startswith("http") and text:
                results.append((href, text))
        return results
    except Exception as e:
        st.error(f"Lỗi: {e}")
        return []

# === Crawl tất cả link cấp 1 ===
def crawl_all_level1(base_url):
    try:
        parsed_base = urlparse(base_url).netloc
        visited = set()
        all_links = set()

        def extract_links_from(url):
            try:
                res = requests.get(url, timeout=10)
                soup = BeautifulSoup(res.text, 'html.parser')
                links = soup.find_all('a', href=True)
                for tag in links:
                    href = tag['href']
                    text = tag.get_text(strip=True)
                    if href.startswith('/'):
                        href = urljoin(url, href)
                    if href.startswith("http") and urlparse(href).netloc == parsed_base and href not in visited:
                        visited.add(href)
                        if text:
                            all_links.add((href, text))
            except:
                pass

        extract_links_from(base_url)
        for href, _ in list(all_links)[:10]:
            extract_links_from(href)

        return sorted(all_links)
    except Exception as e:
        st.error(f"Lỗi: {e}")
        return []

# === Giao diện Streamlit ===
st.set_page_config(page_title="🌐 LinkHunter", layout="wide")
st.title("🌐 LinkHunter - Web Scraper")

# Nhập URL
url_input = st.text_input("🔗 Nhập URL:", "https://vnexpress.net")

# Nút scrape
col1, col2 = st.columns(2)
with col1:
    if st.button("🔄 Tải Links"):
        data_cache.clear()
        data_cache.extend(scrape_links(url_input))
        st.success(f"Đã lấy {len(data_cache)} liên kết từ {url_input}")
with col2:
    if st.button("🌐 Crawl tất cả link cấp 1"):
        data_cache.clear()
        data_cache.extend(crawl_all_level1(url_input))
        st.success(f"Đã crawl {len(data_cache)} liên kết từ cấp 1")

# Hiển thị bảng có link click trực tiếp
if data_cache:
    df = pd.DataFrame(data_cache, columns=["Link", "Text"])
    df["Click"] = df["Link"].apply(lambda x: f"[👉 Mở Link]({x})")

    st.write("### 📋 Danh sách liên kết")
    st.markdown(df.to_markdown(index=False), unsafe_allow_html=True)

    # Tìm kiếm
    keyword = st.text_input("🔍 Nhập từ khóa để tìm kiếm:")
    if st.button("Tìm kiếm"):
        keyword_clean = remove_accents(keyword.lower())
        filtered = [(l, t) for l, t in data_cache
                    if keyword_clean in remove_accents(l.lower()) or keyword_clean in remove_accents(t.lower())]
        st.write(f"🔎 Tìm thấy {len(filtered)} kết quả")
        if filtered:
            df_f = pd.DataFrame(filtered, columns=["Link", "Text"])
            df_f["Click"] = df_f["Link"].apply(lambda x: f"[👉 Mở Link]({x})")
            st.markdown(df_f.to_markdown(index=False), unsafe_allow_html=True)

    # Xuất file
    st.subheader("📥 Xuất dữ liệu")
    excel_name = generate_filename("scraped_links", "xlsx")
    txt_name = generate_filename("scraped_links", "txt")
    html_name = generate_filename("scraped_links", "html")

    # Excel
    excel_bytes = df.to_excel(index=False, engine="xlsxwriter")
    st.download_button("📥 Tải Excel", excel_bytes,
                       file_name=excel_name,
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    # TXT
    txt_content = "\n\n".join([f"{l}\n{t}" for l, t in data_cache])
    st.download_button("📄 Tải TXT", txt_content, file_name=txt_name, mime="text/plain")

    # HTML
    html_content = "<html><body><h2>Danh sách liên kết</h2><table border='1'>" \
                   "<tr><th>Link</th><th>Text</th></tr>" + \
                   "".join([f"<tr><td><a href='{l}'>{t}</a></td><td>{t}</td></tr>" for l, t in data_cache]) + \
                   "</table></body></html>"
    st.download_button("🌍 Tải HTML", html_content, file_name=html_name, mime="text/html")
