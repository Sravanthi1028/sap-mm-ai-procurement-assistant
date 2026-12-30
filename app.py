
import os
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

# =====================================================
# CONFIGURATION
# =====================================================

load_dotenv()

st.set_page_config(
    page_title="SAP MM AI Procurement Assistant",
    page_icon="📦",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

st.title("📦 SAP MM AI Procurement Assistant")
st.caption(
    "Intelligent Procurement | Inventory | MRP | Supplier Risk | AI Copilot"
)
st.divider()


# =====================================================
# DATA LOADING
# =====================================================

def load_csv(filename, columns):
    path = DATA_DIR / filename

    if path.exists():
        try:
            return pd.read_csv(path)
        except Exception as error:
            st.error(f"Unable to read {filename}: {error}")

    return pd.DataFrame(columns=columns)


purchase_orders = load_csv(
    "purchase_orders.csv",
    [
        "PO_Number", "Supplier", "Material", "Plant",
        "Quantity", "Unit", "Net_Price", "Currency", "Status"
    ]
)

inventory = load_csv(
    "inventory.csv",
    [
        "Material", "Plant", "Available_Stock",
        "Reorder_Level", "Unit"
    ]
)

goods_receipts = load_csv(
    "goods_receipts.csv",
    [
        "PO_Number", "Material", "Plant",
        "Ordered_Quantity", "Received_Quantity",
        "Unit", "GR_Status"
    ]
)

invoices = load_csv(
    "invoices.csv",
    [
        "Invoice_Number", "PO_Number", "Supplier",
        "Material", "Invoiced_Quantity",
        "Invoice_Amount", "Currency"
    ]
)

mrp_default = pd.DataFrame(
    [
        ["Electric Motor", "Plant 1 US", 30, 12, 5, "PC"],
        ["Steel Components", "Plant 1 US", 50, 80, 10, "PC"],
        ["Bearing Assembly", "Plant 2 US", 25, 8, 5, "PC"],
        ["Copper Wire", "Plant 1 US", 40, 20, 0, "KG"]
    ],
    columns=[
        "Material", "Plant", "Required_Quantity",
        "Available_Stock", "Expected_Receipts", "Unit"
    ]
)

mrp = load_csv(
    "material_requirements.csv",
    list(mrp_default.columns)
)

if mrp.empty:
    mrp = mrp_default.copy()


supplier_default = pd.DataFrame(
    [
        ["Domestic US Supplier 1", 10, 9, 1, 0, 10000],
        ["Global Components Supplier", 15, 10, 5, 2, 25000],
        ["Industrial Parts Supplier", 12, 11, 1, 1, 18000],
        ["Mechanical Goods Supplier", 8, 5, 3, 2, 12000]
    ],
    columns=[
        "Supplier", "Total_Orders", "On_Time_Deliveries",
        "Late_Deliveries", "Quality_Issues", "Total_Order_Value"
    ]
)

supplier_performance = load_csv(
    "supplier_performance.csv",
    list(supplier_default.columns)
)

if supplier_performance.empty:
    supplier_performance = supplier_default.copy()


# =====================================================
# HELPER FUNCTIONS
# =====================================================

def numeric_sum(data, column):
    if column not in data.columns:
        return 0

    return pd.to_numeric(
        data[column], errors="coerce"
    ).fillna(0).sum()


def generate_ai_response(prompt):
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        return (
            "Gemini API key is missing. "
            "Configure GEMINI_API_KEY in your .env file."
        )

    try:
        from google import genai

        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        return response.text or "No AI response generated."

    except Exception as error:
        return f"AI request failed: {error}"


def calculate_mrp(data):
    result = data.copy()

    for column in [
        "Required_Quantity",
        "Available_Stock",
        "Expected_Receipts"
    ]:
        result[column] = pd.to_numeric(
            result[column], errors="coerce"
        ).fillna(0)

    result["Net_Requirement"] = (
        result["Required_Quantity"]
        - result["Available_Stock"]
        - result["Expected_Receipts"]
    ).clip(lower=0)

    result["MRP_Status"] = result["Net_Requirement"].apply(
        lambda x: "Purchase Required"
        if x > 0 else "Sufficient Stock"
    )

    return result


def calculate_supplier_performance(data):
    result = data.copy()

    columns = [
        "Total_Orders",
        "On_Time_Deliveries",
        "Late_Deliveries",
        "Quality_Issues",
        "Total_Order_Value"
    ]

    for column in columns:
        result[column] = pd.to_numeric(
            result[column], errors="coerce"
        ).fillna(0)

    denominator = result["Total_Orders"].replace(0, float("nan"))

    result["On_Time_Delivery_Percentage"] = (
        result["On_Time_Deliveries"] / denominator * 100
    ).fillna(0).round(2)

    result["Late_Delivery_Percentage"] = (
        result["Late_Deliveries"] / denominator * 100
    ).fillna(0).round(2)

    result["Quality_Issue_Rate"] = (
        result["Quality_Issues"] / denominator * 100
    ).fillna(0).round(2)

    result["Performance_Score"] = (
        result["On_Time_Delivery_Percentage"] * 0.60
        + (100 - result["Quality_Issue_Rate"]).clip(0, 100) * 0.40
    ).round(2)

    def classify_risk(row):
        if row["Total_Orders"] <= 0:
            return "Insufficient Data"

        if (
            row["On_Time_Delivery_Percentage"] < 70
            or row["Quality_Issue_Rate"] > 20
        ):
            return "High Risk"

        if (
            row["On_Time_Delivery_Percentage"] < 85
            or row["Quality_Issue_Rate"] > 10
        ):
            return "Medium Risk"

        return "Low Risk"

    result["Risk_Level"] = result.apply(
        classify_risk, axis=1
    )

    return result


def calculate_inventory(data):
    result = data.copy()

    for column in ["Available_Stock", "Reorder_Level"]:
        result[column] = pd.to_numeric(
            result[column], errors="coerce"
        ).fillna(0)

    result["Stock_Status"] = result.apply(
        lambda row: "Low Stock"
        if row["Available_Stock"] <= row["Reorder_Level"]
        else "Sufficient Stock",
        axis=1
    )

    return result


def calculate_goods_receipts(data):
    result = data.copy()

    for column in ["Ordered_Quantity", "Received_Quantity"]:
        result[column] = pd.to_numeric(
            result[column], errors="coerce"
        ).fillna(0)

    result["Pending_Quantity"] = (
        result["Ordered_Quantity"]
        - result["Received_Quantity"]
    ).clip(lower=0)

    result["Receipt_Status"] = result.apply(
        lambda row: (
            "Received"
            if row["Pending_Quantity"] == 0
            else "Not Received"
            if row["Received_Quantity"] == 0
            else "Partial"
        ),
        axis=1
    )

    return result


def calculate_invoice_verification():
    if (
        invoices.empty
        or purchase_orders.empty
        or goods_receipts.empty
    ):
        return pd.DataFrame()

    po = purchase_orders.copy()
    gr = goods_receipts.copy()
    inv = invoices.copy()

    for data, columns in [
        (po, ["Quantity", "Net_Price"]),
        (gr, ["Received_Quantity"]),
        (inv, ["Invoiced_Quantity", "Invoice_Amount"])
    ]:
        for column in columns:
            data[column] = pd.to_numeric(
                data[column], errors="coerce"
            ).fillna(0)

    received = gr.groupby(
        ["PO_Number", "Material"], as_index=False
    )["Received_Quantity"].sum()

    result = inv.merge(
        po[
            [
                "PO_Number", "Supplier", "Material",
                "Quantity", "Net_Price", "Currency"
            ]
        ].rename(
            columns={
                "Supplier": "PO_Supplier",
                "Material": "PO_Material",
                "Quantity": "PO_Quantity",
                "Net_Price": "PO_Amount",
                "Currency": "PO_Currency"
            }
        ),
        on="PO_Number",
        how="left"
    )

    result = result.merge(
        received,
        on=["PO_Number", "Material"],
        how="left"
    )

    result["Received_Quantity"] = (
        result["Received_Quantity"].fillna(0)
    )

    def check(row):
        if pd.isna(row["PO_Quantity"]):
            return "PO Not Found"

        if (
            row["Supplier"] != row["PO_Supplier"]
            or row["Material"] != row["PO_Material"]
        ):
            return "Supplier / Material Mismatch"

        if row["Currency"] != row["PO_Currency"]:
            return "Currency Mismatch"

        if row["Invoiced_Quantity"] > row["Received_Quantity"]:
            return "Quantity Mismatch"

        if abs(row["Invoice_Amount"] - row["PO_Amount"]) > 0.01:
            return "Amount Mismatch"

        return "Matched"

    result["Verification_Status"] = result.apply(
        check, axis=1
    )

    return result


# =====================================================
# PREPARE ANALYTICS
# =====================================================

mrp_result = calculate_mrp(mrp)
inventory_result = calculate_inventory(inventory)
gr_result = calculate_goods_receipts(goods_receipts)

supplier_result = calculate_supplier_performance(
    supplier_performance
)

invoice_result = calculate_invoice_verification()


# =====================================================
# EXECUTIVE KPI CALCULATIONS
# =====================================================

total_po_value = numeric_sum(
    purchase_orders, "Net_Price"
)

total_stock = numeric_sum(
    inventory_result, "Available_Stock"
)

low_stock_count = (
    len(
        inventory_result[
            inventory_result["Stock_Status"] == "Low Stock"
        ]
    )
    if not inventory_result.empty else 0
)

pending_receipts = numeric_sum(
    gr_result, "Pending_Quantity"
)

net_mrp_requirement = numeric_sum(
    mrp_result, "Net_Requirement"
)

high_risk_suppliers = (
    len(
        supplier_result[
            supplier_result["Risk_Level"] == "High Risk"
        ]
    )
    if not supplier_result.empty else 0
)

invoice_discrepancies = (
    len(
        invoice_result[
            invoice_result["Verification_Status"] != "Matched"
        ]
    )
    if not invoice_result.empty else 0
)


# Illustrative overall health score.
# This is a demo KPI, not an official SAP metric.

delivery_score = (
    supplier_result["On_Time_Delivery_Percentage"].mean()
    if not supplier_result.empty else 0
)

if supplier_result.empty:
    procurement_health_score = 0
else:
    procurement_health_score = max(
        0,
        min(
            100,
            delivery_score
            - high_risk_suppliers * 5
            - low_stock_count * 3
            - invoice_discrepancies * 2
        )
    )

procurement_health_score = round(
    procurement_health_score, 1
)


# =====================================================
# SIDEBAR
# =====================================================

st.sidebar.title("Navigation")

module = st.sidebar.radio(
    "Select Module",
    [
        "Executive Dashboard",
        "Purchase Orders",
        "Supplier Analysis",
        "AI Procurement Assistant",
        "AI Procurement Recommendations",
        "Inventory Management",
        "Goods Receipt Management",
        "Invoice Verification",
        "Material Requirements Planning",
        "Supplier Performance & Risk Analysis",
        "AI Procurement Copilot"
    ]
)

st.sidebar.divider()

st.sidebar.caption(
    "SAP MM AI Assistant | Version 8.0"
)

st.sidebar.metric(
    "Procurement Health",
    f"{procurement_health_score}/100"
)


# =====================================================
# 1. EXECUTIVE DASHBOARD
# =====================================================

if module == "Executive Dashboard":

    st.header("📊 Executive Procurement Dashboard")

    st.write(
        "A consolidated overview of procurement, inventory, "
        "supplier performance and operational risks."
    )

    st.subheader("Executive KPIs")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Purchase Orders",
        len(purchase_orders)
    )

    col2.metric(
        "Total PO Value",
        f"{total_po_value:,.2f}"
    )

    col3.metric(
        "Available Inventory",
        f"{total_stock:,.0f}"
    )

    col4.metric(
        "Pending GR Quantity",
        f"{pending_receipts:,.0f}"
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Net MRP Requirement",
        f"{net_mrp_requirement:,.0f}"
    )

    col2.metric(
        "High-Risk Suppliers",
        high_risk_suppliers
    )

    col3.metric(
        "Invoice Discrepancies",
        invoice_discrepancies
    )

    col4.metric(
        "Low Stock Materials",
        low_stock_count
    )

    st.divider()

    st.subheader("🏥 Procurement Health Score")

    st.metric(
        "Overall Procurement Health",
        f"{procurement_health_score}/100"
    )

    st.progress(
        int(procurement_health_score)
    )

    if procurement_health_score >= 85:
        st.success("Overall procurement indicators look healthy.")
    elif procurement_health_score >= 65:
        st.warning("Some procurement areas require attention.")
    else:
        st.error("Several procurement indicators need review.")

    st.caption(
        "Illustrative score calculated from delivery performance, "
        "supplier risk, low stock and invoice discrepancies."
    )

    st.divider()

    st.subheader("Procurement Risk Summary")

    risk_col1, risk_col2, risk_col3 = st.columns(3)

    risk_col1.metric("High-Risk Suppliers", high_risk_suppliers)
    risk_col2.metric("Low-Stock Materials", low_stock_count)
    risk_col3.metric("Invoice Exceptions", invoice_discrepancies)

    st.subheader("Inventory Status")

    if not inventory_result.empty:
        st.dataframe(
            inventory_result,
            use_container_width=True
        )

    st.subheader("Supplier Performance")

    if not supplier_result.empty:
        st.dataframe(
            supplier_result[
                [
                    "Supplier",
                    "On_Time_Delivery_Percentage",
                    "Performance_Score",
                    "Risk_Level"
                ]
            ],
            use_container_width=True
        )

    st.divider()

    st.subheader("🤖 AI Executive Insights")

    if st.button(
        "Generate Executive Insights",
        type="primary"
    ):

        prompt = f"""
        You are an executive SAP MM procurement analyst.

        EXECUTIVE METRICS:

        Total Purchase Orders: {len(purchase_orders)}
        Total Purchase Order Value: {total_po_value}
        Available Stock: {total_stock}
        Pending Goods Receipt Quantity: {pending_receipts}
        Net MRP Requirement: {net_mrp_requirement}
        High Risk Suppliers: {high_risk_suppliers}
        Invoice Discrepancies: {invoice_discrepancies}
        Low Stock Materials: {low_stock_count}
        Procurement Health Score: {procurement_health_score}

        Supplier Analysis:
        {supplier_result.to_string(index=False)}

        MRP Analysis:
        {mrp_result.to_string(index=False)}

        Provide:
        1. Executive summary.
        2. Major procurement risks.
        3. Inventory and replenishment priorities.
        4. Supplier performance observations.
        5. Recommended management actions.

        Use only the supplied figures.
        Clearly identify this as a demonstration-data analysis.
        """

        with st.spinner("Generating executive insights..."):
            answer = generate_ai_response(prompt)

        st.subheader("AI Executive Analysis")
        st.write(answer)


# =====================================================
# 2. PURCHASE ORDERS
# =====================================================

elif module == "Purchase Orders":

    st.header("📑 Purchase Order Management")

    if purchase_orders.empty:
        st.info("No purchase order records available.")
    else:
        st.dataframe(
            purchase_orders,
            use_container_width=True
        )

        st.metric(
            "Total PO Value",
            f"{total_po_value:,.2f}"
        )

        if "Status" in purchase_orders.columns:
            st.subheader("Purchase Order Status")
            st.bar_chart(
                purchase_orders["Status"].value_counts()
            )


# =====================================================
# 3. SUPPLIER ANALYSIS
# =====================================================

elif module == "Supplier Analysis":

    st.header("🏭 Supplier Analysis")

    if purchase_orders.empty:
        st.info("No supplier data available.")
    else:
        supplier_data = purchase_orders.copy()

        supplier_data["Net_Price"] = pd.to_numeric(
            supplier_data["Net_Price"], errors="coerce"
        ).fillna(0)

        analysis = supplier_data.groupby(
            "Supplier", as_index=False
        ).agg(
            Total_Orders=("PO_Number", "count"),
            Total_Order_Value=("Net_Price", "sum")
        )

        st.dataframe(
            analysis,
            use_container_width=True
        )

        st.bar_chart(
            analysis.set_index("Supplier")["Total_Order_Value"]
        )


# =====================================================
# 4. AI PROCUREMENT ASSISTANT
# =====================================================

elif module == "AI Procurement Assistant":

    st.header("🤖 AI Procurement Assistant")

    question = st.text_area(
        "Ask your procurement question",
        placeholder="Which materials need replenishment?"
    )

    if st.button("Ask AI", type="primary"):

        if not question.strip():
            st.warning("Enter a question first.")
        else:
            prompt = f"""
            You are an SAP MM procurement assistant.

            Purchase Orders:
            {purchase_orders.to_string(index=False)}

            Inventory:
            {inventory_result.to_string(index=False)}

            Goods Receipts:
            {gr_result.to_string(index=False)}

            Invoices:
            {invoice_result.to_string(index=False)}

            MRP:
            {mrp_result.to_string(index=False)}

            Supplier Performance:
            {supplier_result.to_string(index=False)}

            User Question:
            {question}

            Give a clear and practical answer.
            Do not claim to modify SAP records.
            """

            with st.spinner("AI is analyzing..."):
                answer = generate_ai_response(prompt)

            st.subheader("AI Response")
            st.write(answer)


# =====================================================
# 5. AI PROCUREMENT RECOMMENDATIONS
# =====================================================

elif module == "AI Procurement Recommendations":

    st.header("💡 AI Procurement Recommendations")

    if st.button(
        "Generate Procurement Recommendations",
        type="primary"
    ):

        prompt = f"""
        Analyze this SAP MM procurement demonstration data.

        Purchase Orders:
        {purchase_orders.to_string(index=False)}

        Inventory:
        {inventory_result.to_string(index=False)}

        MRP:
        {mrp_result.to_string(index=False)}

        Supplier Performance:
        {supplier_result.to_string(index=False)}

        Provide:
        1. Replenishment recommendations.
        2. Procurement priorities.
        3. Supplier observations.
        4. Procurement risk mitigation.
        5. Actionable recommendations.

        Do not invent information.
        """

        with st.spinner("Generating recommendations..."):
            answer = generate_ai_response(prompt)

        st.subheader("AI Recommendations")
        st.write(answer)


# =====================================================
# 6. INVENTORY MANAGEMENT
# =====================================================

elif module == "Inventory Management":

    st.header("📦 Inventory Management")

    if inventory_result.empty:
        st.info("No inventory data available.")
    else:
        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Materials",
            len(inventory_result)
        )

        col2.metric(
            "Available Stock",
            f"{total_stock:,.0f}"
        )

        col3.metric(
            "Low Stock Items",
            low_stock_count
        )

        st.subheader("Inventory Records")

        st.dataframe(
            inventory_result,
            use_container_width=True
        )

        st.subheader("Stock Quantity")

        st.bar_chart(
            inventory_result.set_index("Material")[
                "Available_Stock"
            ]
        )

        st.subheader("Low Stock Alerts")

        low = inventory_result[
            inventory_result["Stock_Status"] == "Low Stock"
        ]

        if low.empty:
            st.success("No low-stock materials.")
        else:
            st.warning("Replenishment may be required.")
            st.dataframe(low, use_container_width=True)


# =====================================================
# 7. GOODS RECEIPT MANAGEMENT
# =====================================================

elif module == "Goods Receipt Management":

    st.header("🚚 Goods Receipt Management")

    if gr_result.empty:
        st.info("No goods receipt records available.")
    else:
        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Ordered Quantity",
            f"{numeric_sum(gr_result, 'Ordered_Quantity'):,.0f}"
        )

        col2.metric(
            "Received Quantity",
            f"{numeric_sum(gr_result, 'Received_Quantity'):,.0f}"
        )

        col3.metric(
            "Pending Quantity",
            f"{pending_receipts:,.0f}"
        )

        st.subheader("Goods Receipt Records")

        st.dataframe(
            gr_result,
            use_container_width=True
        )

        st.subheader("Receipt Status")

        st.bar_chart(
            gr_result["Receipt_Status"].value_counts()
        )


# =====================================================
# 8. INVOICE VERIFICATION
# =====================================================

elif module == "Invoice Verification":

    st.header("🧾 Invoice Verification (MIRO)")

    if invoice_result.empty:
        st.warning("Required invoice, PO or GR data is missing.")
    else:
        matched = len(
            invoice_result[
                invoice_result["Verification_Status"] == "Matched"
            ]
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Invoices",
            len(invoice_result)
        )

        col2.metric("Matched Invoices", matched)

        col3.metric(
            "Discrepancies",
            len(invoice_result) - matched
        )

        st.subheader("Three-Way Matching Results")

        st.dataframe(
            invoice_result,
            use_container_width=True
        )

        exceptions = invoice_result[
            invoice_result["Verification_Status"] != "Matched"
        ]

        st.subheader("Invoices Requiring Attention")

        if exceptions.empty:
            st.success("All invoices passed prototype checks.")
        else:
            st.warning("Invoice discrepancies detected.")
            st.dataframe(
                exceptions,
                use_container_width=True
            )

        st.info(
            "Prototype verification only. No actual SAP MIRO posting "
            "or payment block is performed."
        )


# =====================================================
# 9. MATERIAL REQUIREMENTS PLANNING
# =====================================================

elif module == "Material Requirements Planning":

    st.header("📊 Material Requirements Planning (MRP)")

    st.info(
        "Net Requirement = Required Quantity - Available Stock "
        "- Expected Receipts"
    )

    if mrp_result.empty:
        st.info("No MRP data available.")
    else:
        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Required Quantity",
            f"{numeric_sum(mrp_result, 'Required_Quantity'):,.0f}"
        )

        col2.metric(
            "Available Stock",
            f"{numeric_sum(mrp_result, 'Available_Stock'):,.0f}"
        )

        col3.metric(
            "Net Requirement",
            f"{net_mrp_requirement:,.0f}"
        )

        st.subheader("MRP Analysis")

        st.dataframe(
            mrp_result,
            use_container_width=True
        )

        st.subheader("Materials Requiring Procurement")

        required = mrp_result[
            mrp_result["Net_Requirement"] > 0
        ]

        if required.empty:
            st.success("No additional procurement required.")
        else:
            st.dataframe(
                required,
                use_container_width=True
            )

        st.bar_chart(
            mrp_result.set_index("Material")[
                "Net_Requirement"
            ]
        )

        if st.button("Generate AI MRP Recommendations"):

            prompt = f"""
            Analyze this MRP data:

            {mrp_result.to_string(index=False)}

            Explain material shortages, procurement priorities
            and recommended actions.
            Do not invent data.
            """

            with st.spinner("Analyzing MRP..."):
                answer = generate_ai_response(prompt)

            st.write(answer)


# =====================================================
# 10. SUPPLIER PERFORMANCE & RISK ANALYSIS
# =====================================================

elif module == "Supplier Performance & Risk Analysis":

    st.header("🏭 Supplier Performance & Risk Analysis")

    if supplier_result.empty:
        st.info("No supplier performance data available.")
    else:
        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Total Suppliers",
            len(supplier_result)
        )

        col2.metric(
            "Average On-Time Delivery",
            f"{supplier_result['On_Time_Delivery_Percentage'].mean():.2f}%"
        )

        col3.metric(
            "High-Risk Suppliers",
            high_risk_suppliers
        )

        col4.metric(
            "Low-Risk Suppliers",
            len(
                supplier_result[
                    supplier_result["Risk_Level"] == "Low Risk"
                ]
            )
        )

        st.subheader("Supplier Scorecard")

        st.dataframe(
            supplier_result,
            use_container_width=True
        )

        st.subheader("On-Time Delivery Performance")

        st.bar_chart(
            supplier_result.set_index("Supplier")[
                "On_Time_Delivery_Percentage"
            ]
        )

        st.subheader("Supplier Risk Classification")

        st.bar_chart(
            supplier_result["Risk_Level"].value_counts()
        )

        risky = supplier_result[
            supplier_result["Risk_Level"].isin(
                ["High Risk", "Medium Risk"]
            )
        ]

        st.subheader("Suppliers Requiring Attention")

        if risky.empty:
            st.success("No medium- or high-risk suppliers.")
        else:
            st.dataframe(
                risky,
                use_container_width=True
            )

        if st.button("Generate AI Supplier Insights"):

            prompt = f"""
            Analyze supplier performance and risk:

            {supplier_result.to_string(index=False)}

            Explain delivery reliability, quality issues,
            supplier risks and improvement recommendations.
            """

            with st.spinner("Analyzing suppliers..."):
                answer = generate_ai_response(prompt)

            st.write(answer)

        st.caption(
            "Supplier scores and risk thresholds are illustrative "
            "and are not official SAP ratings."
        )


# =====================================================
# 11. AI PROCUREMENT COPILOT
# =====================================================

elif module == "AI Procurement Copilot":

    st.header("🧠 AI Procurement Copilot")

    st.write(
        "A unified AI assistant for procurement, inventory, "
        "supplier performance, MRP and invoice analysis."
    )

    if "copilot_history" not in st.session_state:
        st.session_state.copilot_history = []

    for item in st.session_state.copilot_history:
        with st.chat_message(item["role"]):
            st.markdown(item["content"])

    question = st.chat_input(
        "Ask anything about your procurement operations..."
    )

    if question:

        st.session_state.copilot_history.append(
            {
                "role": "user",
                "content": question
            }
        )

        with st.chat_message("user"):
            st.markdown(question)

        context = f"""
        You are an intelligent SAP MM AI Procurement Copilot.

        You help procurement teams understand business data.

        PURCHASE ORDERS:
        {purchase_orders.to_string(index=False)}

        INVENTORY:
        {inventory_result.to_string(index=False)}

        GOODS RECEIPTS:
        {gr_result.to_string(index=False)}

        INVOICES:
        {invoice_result.to_string(index=False)}

        MATERIAL REQUIREMENTS PLANNING:
        {mrp_result.to_string(index=False)}

        SUPPLIER PERFORMANCE:
        {supplier_result.to_string(index=False)}

        EXECUTIVE METRICS:
        Total PO Value: {total_po_value}
        Total Stock: {total_stock}
        Pending Receipts: {pending_receipts}
        Net MRP Requirement: {net_mrp_requirement}
        High Risk Suppliers: {high_risk_suppliers}
        Invoice Discrepancies: {invoice_discrepancies}
        Procurement Health Score: {procurement_health_score}

        USER QUESTION:
        {question}

        Instructions:
        - Answer using the supplied data.
        - Explain calculations clearly.
        - Give actionable procurement recommendations.
        - Do not invent purchase orders, suppliers or quantities.
        - Do not claim to execute SAP transactions.
        - If information is unavailable, say so.
        """

        with st.chat_message("assistant"):

            with st.spinner("Copilot is thinking..."):
                answer = generate_ai_response(context)

            st.markdown(answer)

        st.session_state.copilot_history.append(
            {
                "role": "assistant",
                "content": answer
            }
        )

    if st.session_state.copilot_history:

        if st.button("Clear Copilot Conversation"):
            st.session_state.copilot_history = []
            st.rerun()


# =====================================================
# 12. PROCUREMENT REPORT DOWNLOAD
# =====================================================

st.sidebar.divider()

st.sidebar.subheader("📥 Procurement Report")

report_frames = []

if not purchase_orders.empty:
    frame = purchase_orders.copy()
    frame.insert(0, "Report_Section", "Purchase Orders")
    report_frames.append(frame)

if not inventory_result.empty:
    frame = inventory_result.copy()
    frame.insert(0, "Report_Section", "Inventory")
    report_frames.append(frame)

if not mrp_result.empty:
    frame = mrp_result.copy()
    frame.insert(0, "Report_Section", "MRP")
    report_frames.append(frame)

if not supplier_result.empty:
    frame = supplier_result.copy()
    frame.insert(0, "Report_Section", "Supplier Performance")
    report_frames.append(frame)

if not gr_result.empty:
    frame = gr_result.copy()
    frame.insert(0, "Report_Section", "Goods Receipts")
    report_frames.append(frame)

if not invoice_result.empty:
    frame = invoice_result.copy()
    frame.insert(0, "Report_Section", "Invoice Verification")
    report_frames.append(frame)

if report_frames:
    report = pd.concat(
        report_frames,
        ignore_index=True,
        sort=False
    )

    csv_data = report.to_csv(index=False).encode("utf-8")

    st.sidebar.download_button(
        label="Download Procurement Report",
        data=csv_data,
        file_name="SAP_MM_Procurement_Report.csv",
        mime="text/csv"
    )


# =====================================================
# FOOTER
# =====================================================

st.divider()

st.caption(
    "SAP MM AI Procurement Assistant | Version 8.0"
)

st.caption(
    "Built using Python, Streamlit, Pandas and Gemini AI. "
    "Uses demonstration data and is not connected to a live SAP system."
)
