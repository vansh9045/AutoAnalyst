# AutoAnalyst — 3-minute Hinglish interview demo

## 0:00–0:30 — Problem and design

“AutoAnalyst ek general-purpose business data analysis app hai. Sales ke liye alag app aur expenses ke liye alag code likhne ki zaroorat nahi hai. User apni CSV ya Excel upload karta hai, aur app us file ke columns discover karta hai. Core app completely local hai aur API key required nahi hai. UI Streamlit mein hai, calculations pandas mein, charts Plotly mein, aur SQL queries SQLite mein execute hoti hain.”

## 0:30–1:00 — Upload and understand

Select `sales.xlsx`, then **Orders**.

“Yahaan workbook ke multiple sheets hain; main Orders choose kar raha hoon. Preview, row count, missing values aur duplicate count visible hain. OrderID `001` text ke form mein preserve hota hai. Original data session mein available rehta hai. Date column ko main explicitly Date bana sakta hoon, aur ambiguous dates ke liye day-first ya month-first choose kar sakta hoon. Conversion apply karne se pehle preview milta hai.”

## 1:00–1:30 — Analysis without compulsory cleaning

Open **Explore**, choose **Sum**, **Region**, **Revenue**.

“Cleaning compulsory nahi hai. Revenue by Region calculate karne par North 250 aur South 250 milta hai. Chart ke saath underlying table aur metric definition bhi hai. Filters aur date range change kar sakte hain. Percentage mode mein numerator aur denominator explicitly dikhte hain, so answer verify karna easy hai.”

## 1:30–2:00 — Generality and safe cleaning

Choose `expenses.csv`, then Explore → Sum → Department → Amount. Switch to `tickets.csv`, Explore → Count → Category.

“Same code expenses ke different headers par IT 2000 aur HR 300 calculate karta hai. Text-only tickets mein numeric aggregation unavailable hai, lekin category counts kaam karte hain. Cleaning screen mein whitespace, duplicates aur missing-value operations ka preview aur affected-row count aata hai. Confirmation ke baad apply hota hai, aur undo previous snapshot restore karta hai.”

## 2:00–2:30 — Questions and advanced features

Return to expenses; open **Ask Questions**, enter `total Amount by Department`, build and execute SQL.

“Guided question bina LLM ke SQL generate karta hai. Executed SQL visible hai. Database authorizer writes block karta hai. Ambiguous questions par app clarification maangta hai. Cleaning Lab known values hide karke mean, median aur KNN compare karta hai; recommendation data ko automatically fill nahi karti. Dashboard mein retention, RFM aur forecast hain. Forecast ka chronological backtest simple last-month baseline se compare hota hai.”

## 2:30–3:00 — Reproducibility and engineering

Open **Export** and show workbook download. Open tests in VS Code.

“Workbook mein data, results, cleaning history aur provenance export hote hain. Filename, sheet, filters, metric definition aur relevant SQL se analysis reproduce kiya ja sakta hai. Modules UI se separate hain, isliye unit aur integration testing easy hai. Tests independent pandas totals compare karte hain aur exported workbook reopen karke values verify karte hain. Main limitation in-memory scale aur simple forecasting hai; next steps larger-file processing aur better forecast uncertainty honge.”
