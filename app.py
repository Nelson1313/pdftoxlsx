import re
import pdfplumber
import pandas as pd
import streamlit as st
import io

st.set_page_config(page_title="PDF Rang 1 Extractor")

st.title("📄 PDF Rang 1 data")
st.write("Drag and drop PDF files here 👇")

uploaded_files = st.file_uploader("Upload PDFs", type="pdf", accept_multiple_files=True)


def extract_data(text):
    lines = [l.strip() for l in text.split("\n") if l.strip()]

    result = {
        "Auktion_Nr": None,
        "Price": None,
        "Name": None,
        "Email": None
    }

    # ===== Auktion Nr =====
    for i, line in enumerate(lines):
        if "Auktion Nr." in line:
            for j in range(i, min(i + 10, len(lines))):
                match = re.search(r"\b\d{5,}\b", lines[j])
                if match:
                    result["Auktion_Nr"] = match.group(0)
                    break
            break

    # ===== Rang 1 =====
    for i, line in enumerate(lines):
        if re.search(r"\b1\s+\-?\d+\s+CHF\b", line):

            # Ár
            price_match = re.search(r"1\s+(\-?\d+)\s+CHF", line)
            if price_match:
                result["Price"] = price_match.group(1)

            # Név
            result["Name"] = line.split("CHF", 1)[-1].strip()

            # Email keresés
            for j in range(i, min(i + 10, len(lines))):
                match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]+", lines[j])
                if match:
                    result["Email"] = match.group(0)
                    break

            break

    return result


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

            result = extract_data(text)

            if (
                result["Price"] and
                result["Name"] and
                result["Email"]
            ):
                result["File"] = uploaded_file.name
                all_results.append(result)
            else:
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

        st.write(f"Processed files: {len(all_results)}")

    else:
        st.error("No relevant data could be extracted from any of the uploaded PDFs")