import re
import pdfplumber
import pandas as pd
import streamlit as st
import io

st.set_page_config(page_title="PDF Auktion Extractor")

st.title("📄 PDF Auktion data")
st.write("Drag and drop PDF files here 👇")

uploaded_files = st.file_uploader("Upload PDFs", type="pdf", accept_multiple_files=True)


def extract_data(text):
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    results = []

    # ===== Auktion Nr =====
    auktion_nr = None
    for i, line in enumerate(lines):
        if "Auktion Nr." in line:
            for j in range(i, min(i + 10, len(lines))):
                match = re.search(r"\b\d{5,}\b", lines[j])
                if match:
                    auktion_nr = match.group(0)
                    break
            break

    # ===== Rang 1–3 =====
    for i, line in enumerate(lines):

        rank_match = re.search(r"\b([1-3])\s+\-?[0-9’']+\s+CHF\b", line)
        if rank_match:
            rank = rank_match.group(1)

            # ===== Ár (minden formátum) =====
            price = None
            price_match = re.search(r"\b\d+\s+(-?[0-9’']+)\s+CHF\b", line)

            if price_match:
                raw_price = price_match.group(1)
                price = raw_price.replace("’", "").replace("'", "")
                try:
                    price = int(price)
                except:
                    pass

            # ===== Név =====
            name = line.split("CHF", 1)[-1].strip()

            # ===== Email =====
            email = None
            for j in range(i, min(i + 10, len(lines))):
                match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]+", lines[j])
                if match:
                    email = match.group(0)
                    break

            results.append({
                "Auktion_Nr": auktion_nr,
                "Rank": rank,
                "Price": price,
                "Name": name,
                "Email": email
            })

    return results


# ===== MAIN =====
if uploaded_files:
    all_results = []

    for uploaded_file in uploaded_files:
        st.write("Processing:", uploaded_file.name)

        try:
            with pdfplumber.open(uploaded_file) as pdf:
                text = ""
                for page in pdf.pages:
                    t = page.extract_text()
                    if t:
                        text += t + "\n"

            results = extract_data(text)

            valid_found = False

            for result in results:
                if result["Price"] and result["Name"] and result["Email"]:
                    result["File"] = uploaded_file.name
                    all_results.append(result)
                    valid_found = True

            if not valid_found:
                st.warning(f"Not relevant PDF: {uploaded_file.name}")

        except Exception as e:
            st.error(f"Error {uploaded_file.name}: {e}")

    # ===== RESULT =====
    if all_results:
        df = pd.DataFrame(all_results)

        st.success("Processing complete!")
        st.dataframe(df)

        output = io.BytesIO()
        df.to_excel(output, index=False, engine='openpyxl')

        st.download_button(
            "Download all data as Excel",
            data=output.getvalue(),
            file_name="summary_data.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

        st.write(f"Extracted rows: {len(all_results)}")

    else:
        st.error("No relevant data could be extracted from any of the uploaded PDFs")