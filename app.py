import base64, html, sqlite3, uuid
from datetime import date, timedelta
from urllib.parse import quote
import streamlit as st

st.set_page_config(page_title="ParcelReady", page_icon="📦", layout="centered")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;800&display=swap');
html, body, h1, h2, h3, p, label, button, input, textarea {font-family:'Nunito',sans-serif !important}
.tag{display:inline-block;padding:3px 12px;border-radius:20px;font-weight:600;font-size:.85rem;color:#35304A}
.road{display:flex;gap:6px;margin:8px 0 16px}
.road div{flex:1;text-align:center;font-size:.8rem;padding-top:8px;border-top:6px solid #E8E4F3}
.road div.on{border-color:#8FCFB5;font-weight:800}
</style>""", unsafe_allow_html=True)

COLORS = {"Awaiting reply": "#FFE9B8", "Change requested": "#FFD6C9", "Confirmed": "#CDEEDF",
          "Dispatched": "#D5E6FA", "Delivery missed": "#FFD6C9", "Reattempt requested": "#E6DCF8",
          "Delivered": "#BFE8CF", "RTO": "#F6C9D2", "Cancelled": "#E5E3EA"}
BEFORE_DISPATCH = ["Awaiting reply", "Change requested", "Confirmed"]
FIELDS = ["id", "name", "phone", "product", "size", "colour", "amount", "address",
          "eta", "status", "via", "note", "image"]

def db(sql, args=()):
    con = sqlite3.connect("parcelready.db")
    with con:
        con.execute(f"CREATE TABLE IF NOT EXISTS orders({FIELDS[0]} TEXT PRIMARY KEY,{','.join(FIELDS[1:])})")
        rows = con.execute(sql, args).fetchall()
    con.close()
    return [dict(zip(FIELDS, r)) for r in rows]

def add(**o):
    o = {"id": uuid.uuid4().hex[:12], "status": "Awaiting reply", "via": "", "note": "", "image": None, **o}
    db(f"INSERT INTO orders VALUES({','.join('?' * len(FIELDS))})", [o[f] for f in FIELDS])

def update(oid, **changes):
    db(f"UPDATE orders SET {','.join(k + '=?' for k in changes)} WHERE id=?", [*changes.values(), oid])
    st.rerun()

def tag(status):
    st.markdown(f"<span class='tag' style='background:{COLORS[status]}'>{status}</span>", unsafe_allow_html=True)

def wa(phone, text):
    digits = "".join(c for c in phone if c.isdigit())
    return f"https://wa.me/{'91' + digits if len(digits) == 10 else digits}?text={quote(text)}"

def summary(o):
    left, right = st.columns([1, 2])
    if o["image"]:
        left.image(base64.b64decode(o["image"]))
    else:
        left.markdown("<div style='font-size:64px;text-align:center;background:#F0ECFA;border-radius:16px'>🛍️</div>", unsafe_allow_html=True)
    right.subheader(o["product"])
    right.write(f"Size {o['size']}, {o['colour']}")
    right.write(f"**Pay ₹{o['amount']:,.0f} in cash on delivery**")
    right.write(f"Expected by {date.fromisoformat(o['eta']):%d %b %Y}")
    right.text(o["address"])

def road(status):
    step = {"Awaiting reply": 0, "Change requested": 0, "Confirmed": 1, "Dispatched": 2,
            "Delivery missed": 2, "Reattempt requested": 2, "Delivered": 3}.get(status, -1)
    cells = "".join(f"<div class='{'on' if i <= step else ''}'>{t}</div>"
                    for i, t in enumerate(["Ordered", "Confirmed", "On the way", "Delivered"]))
    st.markdown(f"<div class='road'>{cells}</div>", unsafe_allow_html=True)

def customer_page(oid):
    found = db("SELECT * FROM orders WHERE id=?", (oid,))
    if not found:
        st.error("We couldn't find this order. Please ask the seller for a new link.")
        return
    o = found[0]
    s = o["status"]
    st.title(f"Hi {o['name']}, here is your order")
    road(s)
    with st.container(border=True):
        summary(o)
    if s in BEFORE_DISPATCH:
        if s == "Change requested":
            st.info("Your change has been sent. The seller will check it and confirm.")
        elif s == "Confirmed":
            st.success("Order confirmed. You don't need to do anything else.")
        else:
            st.write("Nothing to pay now. Please check the details.")
            if st.button("Confirm order", type="primary", use_container_width=True):
                update(oid, status="Confirmed", via="Link")
        with st.expander("Change size, colour or address"):
            with st.form("change"):
                size = st.text_input("Size", o["size"])
                colour = st.text_input("Colour", o["colour"])
                address = st.text_area("Delivery address", o["address"])
                if st.form_submit_button("Send change to seller"):
                    note = f"Was: size {o['size']}, {o['colour']}, {o['address']}"
                    update(oid, size=size, colour=colour, address=address, note=note, status="Change requested")
        with st.expander("Cancel order"):
            st.write("Changed your mind? Cancelling now saves the seller a wasted trip.")
            if st.button("Cancel my order"):
                update(oid, status="Cancelled", via="Link")
    elif s == "Dispatched":
        st.info(f"Your parcel is on the way. Please keep ₹{o['amount']:,.0f} ready.")
    elif s == "Delivery missed":
        st.warning("The courier missed you. Do you still want this order?")
        if st.button("Yes, please try again", type="primary"):
            update(oid, status="Reattempt requested")
        if st.button("No, I don't want it"):
            update(oid, note="Customer declined after missed delivery", status="RTO")
    elif s == "Reattempt requested":
        st.info("Request sent. Another attempt depends on the courier's availability.")
    elif s == "Delivered":
        st.success("Delivered. Thank you for your order!")
    elif s == "Cancelled":
        st.info("This order is cancelled.")
    else:
        st.info("This parcel is being returned to the seller. Message them if this is a mistake.")

def order_card(o, base):
    s, oid = o["status"], o["id"]
    with st.expander(f"{o['name']}: {o['product']}, ₹{o['amount']:,.0f} ({s})"):
        tag(s)
        road(s)
        summary(o)
        if o["via"]:
            st.caption(f"Customer response recorded by: {o['via']}")
        if o["note"]:
            st.caption(o["note"])
        link = f"{base.rstrip('/')}/?order={oid}"
        if s in BEFORE_DISPATCH:
            msg = f"Hi {o['name']}, please check your order for {o['product']}. Nothing to pay now: {link}"
            st.link_button("Send order on WhatsApp", wa(o["phone"], msg))
            st.markdown(f"[Preview customer page](/?order={oid})")
            if s == "Change requested" and st.button("Approve change", key="a" + oid, type="primary"):
                update(oid, status="Confirmed", via="Link")
            if s == "Awaiting reply":
                via = st.radio("Customer replied another way?", ["WhatsApp chat", "Phone call"], horizontal=True, key="v" + oid)
                if st.button("Mark confirmed", key="c" + oid):
                    update(oid, status="Confirmed", via=via)
            ok = s == "Confirmed"
            if s == "Awaiting reply":
                st.warning("No reply yet. This may only mean the customer is busy. Try a call before deciding.")
                ok = st.checkbox("Dispatch anyway (my decision)", key="d" + oid)
            if st.button("Mark dispatched", key="s" + oid, disabled=not ok):
                update(oid, status="Dispatched")
            if st.button("Cancel order", key="x" + oid):
                update(oid, status="Cancelled")
        elif s in ["Dispatched", "Delivery missed", "Reattempt requested"]:
            msg = (f"Hi {o['name']}, your {o['product']} is expected by {o['eta']}. "
                   f"Please keep ₹{o['amount']:,.0f} ready. Details: {link}")
            st.link_button("Send delivery reminder", wa(o["phone"], msg))
            st.markdown(f"[Preview customer page](/?order={oid})")
            if st.button("Delivered", key="ok" + oid, type="primary"):
                update(oid, status="Delivered")
            if s == "Dispatched" and st.button("Delivery missed", key="m" + oid):
                update(oid, status="Delivery missed")
            if s == "Reattempt requested" and st.button("Courier booked for another attempt", key="r" + oid):
                update(oid, status="Dispatched", note="Second attempt arranged")
            if st.button("Returned to seller (RTO)", key="t" + oid):
                update(oid, status="RTO")

def load_samples():
    eta = str(date.today() + timedelta(days=4))
    for name, product, size, colour, amount, status in [
            ("Asha", "Cotton kurti", "M", "Lavender", 899, "Awaiting reply"),
            ("Meera", "Linen co-ord set", "L", "Sage", 1499, "Confirmed"),
            ("Ritu", "Printed dupatta", "Free", "Peach", 499, "Delivery missed"),
            ("Kiran", "Anarkali dress", "S", "Blue", 1299, "Delivered"),
            ("Pooja", "Palazzo pants", "XL", "Black", 699, "RTO")]:
        add(name=name, phone="0000000000", product=product, size=size, colour=colour, amount=amount,
            address="Sample address, Ahmedabad 380001", eta=eta, status=status)

def seller_page():
    st.title("📦 ParcelReady")
    st.write("Check the order before the parcel leaves. Customers pay nothing upfront.")
    base = st.sidebar.text_input("App address (used in customer links)", "https://parcelready.streamlit.app/")
    if st.sidebar.button("Load sample orders"):
        load_samples()
    if st.sidebar.button("Clear all orders"):
        db("DELETE FROM orders")
    orders = db("SELECT * FROM orders ORDER BY rowid DESC")
    t1, t2, t3 = st.tabs(["Orders", "New order", "Results"])

    with t2, st.form("new", clear_on_submit=True):
        a, b = st.columns(2)
        name = a.text_input("Customer name")
        phone = b.text_input("WhatsApp number")
        product = st.text_input("Product")
        size = a.text_input("Size")
        colour = b.text_input("Colour")
        amount = a.number_input("Total payable (₹)", min_value=1, value=500)
        eta = b.date_input("Expected delivery", date.today() + timedelta(days=5), min_value=date.today())
        address = st.text_area("Delivery address")
        pic = st.file_uploader("Product photo (optional)", ["png", "jpg", "jpeg"])
        if st.form_submit_button("Create order", type="primary"):
            digits = "".join(c for c in phone if c.isdigit())
            if not all([name, product, size, colour, address]) or len(digits) < 10:
                st.error("Fill in every field, with a phone number of at least 10 digits.")
            else:
                add(name=name, phone=phone, product=product, size=size, colour=colour, amount=amount,
                    address=address, eta=str(eta),
                    image=base64.b64encode(pic.getvalue()).decode() if pic else None)
                st.session_state.saved = True
                st.rerun()

    with t1:
        if st.session_state.pop("saved", False):
            st.success("Order created. Open it below to send it on WhatsApp.")
        choice = st.selectbox("Show", ["All", *COLORS])
        shown = [o for o in orders if choice in ("All", o["status"])]
        if not shown:
            st.info("No orders here. Create one, or load sample orders from the sidebar.")
        for o in shown:
            order_card(o, base)

    with t3:
        count = lambda s: sum(o["status"] == s for o in orders)
        done, rto = count("Delivered"), count("RTO")
        a, b, c = st.columns(3)
        a.metric("Successful deliveries", done)
        b.metric("RTO rate", f"{rto / (done + rto):.0%}" if done + rto else "No data")
        c.metric("Cancelled before dispatch", count("Cancelled"))
        cost = st.number_input("Shipping cost lost per RTO (₹, your estimate)", min_value=0, value=120)
        st.write(f"Estimated loss from returns: **₹{rto * cost:,.0f}**")
        st.caption("Success means RTO falls while successful deliveries hold steady or rise. "
                   "A lower RTO caused by fewer genuine orders is not a win. Sample orders are made-up data.")

oid = st.query_params.get("order")
customer_page(oid) if oid else seller_page()
