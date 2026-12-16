from datetime import datetime
from pathlib import Path
import html
import pandas as pd
import streamlit as st

# ---------------------------------------------------------
# BILLING & INVENTORY MANAGEMENT SYSTEM
# Built with Streamlit + Pandas + CSV
# ---------------------------------------------------------

BASE_DIR = Path(__file__).parent
PRODUCTS_FILE = BASE_DIR / "products.csv"
BILLS_FILE = BASE_DIR / "bills.csv"

PRODUCT_COLUMNS = ["product_id", "name", "price", "stock"]
BILL_COLUMNS = ["bill_id", "date", "items", "subtotal", "discount", "gst", "total"]


st.set_page_config(
    page_title="Billing & Inventory Management System",
    page_icon="🧾",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ----------------------------- DATA -----------------------------

def load_products():
    if PRODUCTS_FILE.exists():
        try:
            df = pd.read_csv(PRODUCTS_FILE)
        except Exception:
            df = pd.DataFrame(columns=PRODUCT_COLUMNS)
    else:
        df = pd.DataFrame(columns=PRODUCT_COLUMNS)

    for col in PRODUCT_COLUMNS:
        if col not in df.columns:
            df[col] = 0 if col in ("price", "stock") else ""

    df = df[PRODUCT_COLUMNS].copy()
    df["product_id"] = df["product_id"].fillna("").astype(str)
    df["name"] = df["name"].fillna("").astype(str)
    df["price"] = pd.to_numeric(df["price"], errors="coerce").fillna(0.0)
    df["stock"] = pd.to_numeric(df["stock"], errors="coerce").fillna(0).astype(int)
    return df


def save_products(df):
    df[PRODUCT_COLUMNS].to_csv(PRODUCTS_FILE, index=False)


def load_bills():
    if BILLS_FILE.exists():
        try:
            df = pd.read_csv(BILLS_FILE)
        except Exception:
            df = pd.DataFrame(columns=BILL_COLUMNS)
    else:
        df = pd.DataFrame(columns=BILL_COLUMNS)

    # Backward compatibility with the earlier app's bills.csv
    for col in BILL_COLUMNS:
        if col not in df.columns:
            if col in ("subtotal", "discount", "gst"):
                df[col] = 0.0
            elif col == "total" and "total" not in df.columns:
                df[col] = 0.0
            else:
                df[col] = "" if col not in ("total",) else 0.0

    df["total"] = pd.to_numeric(df["total"], errors="coerce").fillna(0.0)
    for col in ("subtotal", "discount", "gst"):
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    return df[BILL_COLUMNS]


def save_bill(row):
    bills = load_bills()
    bills = pd.concat([bills, pd.DataFrame([row])], ignore_index=True)
    bills.to_csv(BILLS_FILE, index=False)


def money(value):
    return f"₹{float(value):,.2f}"


# ----------------------------- STYLE -----------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: #f5f7fb; color: #202938; }
[data-testid="stSidebar"] {
    background: #ffffff;
    border-right: 1px solid #e7ebf2;
}
[data-testid="stSidebar"] > div { padding-top: 1.4rem; }
.block-container { max-width: 1500px; padding-top: 1.7rem; padding-bottom: 3rem; }
h1, h2, h3, h4, p, label { color: #202938; }
.brand {
    font-size: 1.15rem; font-weight: 800; letter-spacing: -.3px;
    color: #17263c; line-height: 1.35;
}
.brand-sub { color: #8994a5; font-size: .72rem; letter-spacing: 1.4px; font-weight: 700; }
.hero {
    background: linear-gradient(115deg, #172d49 0%, #315b82 100%);
    padding: 27px 30px; border-radius: 18px; color: white; margin: 12px 0 22px;
}
.hero h2 { color: white !important; font-size: 1.65rem; margin: 0 0 7px; }
.hero p { color: #dce8f5 !important; margin: 0; }
.eyebrow { color: #91b7dc; font-size: .72rem; font-weight: 700; letter-spacing: 1.5px; margin-bottom: 8px; }
.section-title { font-size: 1.05rem; font-weight: 800; margin: 1.2rem 0 .65rem; color: #26354a; }
div[data-testid="stMetric"] {
    background: white; border: 1px solid #e7ebf2; border-radius: 14px;
    padding: 16px 18px; box-shadow: 0 4px 16px rgba(30,50,80,.035);
}
div[data-testid="stMetricLabel"] { color: #78869a; }
div[data-testid="stMetricValue"] { color: #1d2b3e; font-weight: 800; }
div.stButton > button, div.stFormSubmitButton > button, .stDownloadButton > button {
    border-radius: 9px; min-height: 2.55rem; font-weight: 700;
}
div[data-testid="stDataFrame"] { border: 1px solid #e7ebf2; border-radius: 12px; overflow: hidden; }
div[data-baseweb="input"] input, div[data-baseweb="select"] { border-radius: 8px; }
hr { border-color: #e7ebf2; }
.small-muted { color: #8994a5; font-size: .84rem; }
</style>
""", unsafe_allow_html=True)


# ----------------------------- SESSION STATE -----------------------------

if "cart" not in st.session_state:
    st.session_state.cart = []
if "last_bill" not in st.session_state:
    st.session_state.last_bill = None


products = load_products()
bills = load_bills()
total_stock = int(products["stock"].sum()) if not products.empty else 0
total_sales = float(bills["total"].sum()) if not bills.empty else 0.0
low_stock_count = int(((products["stock"] > 0) & (products["stock"] <= 5)).sum()) if not products.empty else 0


# ----------------------------- SIDEBAR -----------------------------

with st.sidebar:
    st.markdown('<div class="brand">▦ Billing & Inventory</div>', unsafe_allow_html=True)
    st.markdown('<div class="brand-sub">MANAGEMENT SYSTEM</div>', unsafe_allow_html=True)
    st.divider()
    page = st.radio(
        "MAIN MENU",
        ["Dashboard", "Products & Stock", "Create Bill", "Sales Reports"],
        label_visibility="visible",
    )
    st.divider()
    st.caption("SYSTEM")
    st.markdown("**Store Management Workspace**")
    st.caption("Python · Streamlit · Pandas")
    st.markdown("<br>", unsafe_allow_html=True)
    st.caption("Manage products, billing and stock in one place.")


# ----------------------------- DASHBOARD -----------------------------

if page == "Dashboard":
    st.title("Dashboard")
    st.caption("A quick overview of your store activity.")

    st.markdown("""
    <div class="hero">
      <div class="eyebrow">STORE OVERVIEW</div>
      <h2>Welcome to your workspace</h2>
      <p>Manage inventory, create customer bills and keep track of sales.</p>
    </div>
    """, unsafe_allow_html=True)

    a, b, c, d = st.columns(4)
    a.metric("Total Products", len(products))
    b.metric("Stock Units", total_stock)
    c.metric("Total Bills", len(bills))
    d.metric("Total Revenue", money(total_sales))

    left, right = st.columns([1.25, 1])
    with left:
        st.markdown('<div class="section-title">Inventory Overview</div>', unsafe_allow_html=True)
        if products.empty:
            st.info("No products yet. Add your first product in Products & Stock.")
        else:
            display = products.copy()
            display["Status"] = display["stock"].apply(
                lambda x: "Out of stock" if x == 0 else ("Low stock" if x <= 5 else "In stock")
            )
            st.dataframe(display, use_container_width=True, hide_index=True)
    with right:
        st.markdown('<div class="section-title">Stock Alerts</div>', unsafe_allow_html=True)
        if products.empty:
            st.info("Stock alerts will appear here.")
        else:
            alerts = products[products["stock"] <= 5][["product_id", "name", "stock"]]
            if alerts.empty:
                st.success("All products have more than 5 units in stock.")
            else:
                st.warning(f"{len(alerts)} product(s) need stock attention.")
                st.dataframe(alerts, use_container_width=True, hide_index=True)

        st.markdown('<div class="section-title">Recent Bills</div>', unsafe_allow_html=True)
        if bills.empty:
            st.info("No bills generated yet.")
        else:
            st.dataframe(bills.tail(5).iloc[::-1][["bill_id", "date", "total"]],
                         use_container_width=True, hide_index=True)


# ----------------------------- PRODUCTS & STOCK -----------------------------

elif page == "Products & Stock":
    st.title("Products & Stock")
    st.caption("Add products, edit product details and manage available stock.")

    tab_add, tab_manage, tab_stock = st.tabs(["＋ Add Product", "Manage Products", "Update Stock"])

    with tab_add:
        with st.form("add_product_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            pid = c1.text_input("Product ID", placeholder="P101")
            name = c2.text_input("Product Name", placeholder="USB Cable")
            c3, c4 = st.columns(2)
            price = c3.number_input("Selling Price (₹)", min_value=0.0, step=1.0, format="%.2f")
            stock = c4.number_input("Opening Stock", min_value=0, step=1)
            submitted = st.form_submit_button("Save Product", type="primary", use_container_width=True)

        if submitted:
            current = load_products()
            pid_clean = pid.strip()
            name_clean = name.strip()
            if not pid_clean or not name_clean:
                st.error("Product ID and Product Name are required.")
            elif pid_clean in current["product_id"].values:
                st.error("This Product ID already exists.")
            else:
                new_row = pd.DataFrame([{
                    "product_id": pid_clean, "name": name_clean,
                    "price": float(price), "stock": int(stock)
                }])
                save_products(pd.concat([current, new_row], ignore_index=True))
                st.success(f"{name_clean} added successfully.")
                st.rerun()

    with tab_manage:
        current = load_products()
        if current.empty:
            st.info("No products added yet.")
        else:
            st.dataframe(current, use_container_width=True, hide_index=True)
            st.markdown("#### Edit or delete a product")
            chosen = st.selectbox(
                "Choose Product",
                current["product_id"].tolist(),
                format_func=lambda x: f"{x} — {current.loc[current['product_id'] == x, 'name'].iloc[0]}",
                key="manage_product_choice",
            )
            row = current[current["product_id"] == chosen].iloc[0]
            with st.form("edit_product_form"):
                e1, e2 = st.columns(2)
                new_name = e1.text_input("Product Name", value=row["name"])
                new_price = e2.number_input("Price (₹)", min_value=0.0, value=float(row["price"]), step=1.0)
                save_edit = st.form_submit_button("Save Changes", type="primary")
            if save_edit:
                latest = load_products()
                idx = latest.index[latest["product_id"] == chosen][0]
                latest.loc[idx, "name"] = new_name.strip()
                latest.loc[idx, "price"] = float(new_price)
                save_products(latest)
                st.success("Product details updated.")
                st.rerun()

            confirm_delete = st.checkbox("I confirm that I want to delete this product.")
            if st.button("Delete Selected Product", disabled=not confirm_delete):
                latest = load_products()
                latest = latest[latest["product_id"] != chosen]
                save_products(latest)
                st.success("Product deleted.")
                st.rerun()

    with tab_stock:
        current = load_products()
        if current.empty:
            st.info("Add a product before updating stock.")
        else:
            chosen_stock = st.selectbox(
                "Select Product",
                current["product_id"].tolist(),
                format_func=lambda x: f"{x} — {current.loc[current['product_id'] == x, 'name'].iloc[0]} (Stock: {int(current.loc[current['product_id'] == x, 'stock'].iloc[0])})",
                key="stock_product_choice",
            )
            quantity = st.number_input("Quantity to Add", min_value=1, step=1, key="stock_add_qty")
            if st.button("Update Stock", type="primary"):
                latest = load_products()
                idx = latest.index[latest["product_id"] == chosen_stock][0]
                latest.loc[idx, "stock"] = int(latest.loc[idx, "stock"]) + int(quantity)
                save_products(latest)
                st.success("Stock updated successfully.")
                st.rerun()


# ----------------------------- CREATE BILL -----------------------------

elif page == "Create Bill":
    st.title("Create Bill")
    st.caption("Add products to the cart, apply discount and GST, then save the bill.")

    products = load_products()
    if products.empty:
        st.warning("No products available. Add products in Products & Stock first.")
    else:
        available = products[products["stock"] > 0]
        if available.empty:
            st.warning("All products are currently out of stock.")
        else:
            with st.container(border=True):
                st.markdown("#### Add items")
                options = available["product_id"].tolist()
                selected_pid = st.selectbox(
                    "Select Product",
                    options,
                    format_func=lambda x: f"{available.loc[available['product_id'] == x, 'name'].iloc[0]} — {money(available.loc[available['product_id'] == x, 'price'].iloc[0])} (Stock: {int(available.loc[available['product_id'] == x, 'stock'].iloc[0])})",
                )
                selected = available[available["product_id"] == selected_pid].iloc[0]
                q1, q2 = st.columns([1, 2])
                qty = q1.number_input(
                    "Quantity", min_value=1, max_value=int(selected["stock"]),
                    value=1, step=1
                )
                q2.markdown(f"**Unit price:** {money(selected['price'])}")
                if st.button("＋ Add to Bill", type="primary"):
                    existing = next((x for x in st.session_state.cart if x["product_id"] == selected_pid), None)
                    already = existing["qty"] if existing else 0
                    if already + int(qty) > int(selected["stock"]):
                        st.error(f"Only {int(selected['stock'])} units are available.")
                    elif existing:
                        existing["qty"] += int(qty)
                        existing["subtotal"] = existing["qty"] * existing["price"]
                        st.success("Item quantity updated.")
                    else:
                        st.session_state.cart.append({
                            "product_id": selected_pid,
                            "name": selected["name"],
                            "price": float(selected["price"]),
                            "qty": int(qty),
                            "subtotal": float(selected["price"]) * int(qty),
                        })
                        st.success("Product added to bill.")

    st.divider()
    st.markdown("#### Current Bill")
    if not st.session_state.cart:
        st.info("Your bill is empty. Add a product to begin.")
    else:
        cart_df = pd.DataFrame(st.session_state.cart)
        st.dataframe(cart_df, use_container_width=True, hide_index=True)
        subtotal = float(cart_df["subtotal"].sum())

        c1, c2 = st.columns(2)
        discount_percent = c1.number_input("Discount (%)", min_value=0.0, max_value=100.0, value=0.0, step=1.0)
        gst_percent = c2.number_input("GST (%)", min_value=0.0, max_value=100.0, value=0.0, step=1.0)

        discount_amount = subtotal * discount_percent / 100
        taxable_amount = subtotal - discount_amount
        gst_amount = taxable_amount * gst_percent / 100
        grand_total = taxable_amount + gst_amount

        x1, x2, x3, x4 = st.columns(4)
        x1.metric("Subtotal", money(subtotal))
        x2.metric("Discount", money(discount_amount))
        x3.metric("GST", money(gst_amount))
        x4.metric("Grand Total", money(grand_total))

        b1, b2 = st.columns(2)
        with b1:
            if st.button("Generate & Save Bill", type="primary", use_container_width=True):
                latest = load_products()
                stock_ok = True
                for item in st.session_state.cart:
                    match = latest.index[latest["product_id"] == item["product_id"]].tolist()
                    if not match or int(latest.loc[match[0], "stock"]) < int(item["qty"]):
                        stock_ok = False
                        st.error(f"Insufficient stock for {item['name']}.")
                        break

                if stock_ok:
                    for item in st.session_state.cart:
                        idx = latest.index[latest["product_id"] == item["product_id"]][0]
                        latest.loc[idx, "stock"] = int(latest.loc[idx, "stock"]) - int(item["qty"])
                    save_products(latest)

                    summary = ", ".join(f"{item['name']} x{item['qty']}" for item in st.session_state.cart)
                    now = datetime.now()
                    bill_id = f"BILL-{now.strftime('%Y%m%d%H%M%S')}"
                    save_bill({
                        "bill_id": bill_id,
                        "date": now.strftime("%Y-%m-%d %H:%M:%S"),
                        "items": summary,
                        "subtotal": round(subtotal, 2),
                        "discount": round(discount_amount, 2),
                        "gst": round(gst_amount, 2),
                        "total": round(grand_total, 2),
                    })
                    st.session_state.last_bill = {
                        "bill_id": bill_id, "date": now.strftime("%Y-%m-%d %H:%M:%S"),
                        "items": summary, "subtotal": subtotal,
                        "discount": discount_amount, "gst": gst_amount, "total": grand_total
                    }
                    st.session_state.cart = []
                    st.success(f"Bill {bill_id} saved. Inventory stock has been updated.")
                    st.rerun()
        with b2:
            if st.button("Clear Bill", use_container_width=True):
                st.session_state.cart = []
                st.rerun()

    if st.session_state.last_bill:
        st.divider()
        st.success(f"Last saved bill: {st.session_state.last_bill['bill_id']}")
        st.json(st.session_state.last_bill)


# ----------------------------- SALES REPORTS -----------------------------

elif page == "Sales Reports":
    st.title("Sales Reports")
    st.caption("Review saved bills and monitor store revenue.")

    bills = load_bills()
    total_revenue = float(bills["total"].sum()) if not bills.empty else 0.0
    total_discount = float(bills["discount"].sum()) if not bills.empty else 0.0
    total_gst = float(bills["gst"].sum()) if not bills.empty else 0.0

    a, b, c = st.columns(3)
    a.metric("Total Revenue", money(total_revenue))
    b.metric("Total Bills", len(bills))
    c.metric("Discount Given", money(total_discount))

    st.markdown('<div class="section-title">Saved Bills</div>', unsafe_allow_html=True)
    if bills.empty:
        st.info("No bills generated yet.")
    else:
        st.dataframe(bills.iloc[::-1], use_container_width=True, hide_index=True)
        st.download_button(
            "Download Sales Report (CSV)",
            data=bills.to_csv(index=False).encode("utf-8"),
            file_name="sales_report.csv",
            mime="text/csv",
            use_container_width=True,
        )

    st.caption(f"GST collected (recorded): {money(total_gst)}")


# ----------------------------- FOOTER -----------------------------

st.divider()
st.caption("Billing & Inventory Management System  •  Streamlit")
