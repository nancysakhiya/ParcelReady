# ParcelReady (prototype)
Run:
    pip install -r requirements.txt
    streamlit run app.py

## 3-minute demo
1. Sidebar: "Load sample orders".
2. Orders: open Asha's order, then "Preview customer page". Confirm it, or change the size.
3. Back on the dashboard, approve any change and mark it dispatched.
4. Send the delivery reminder, mark "Delivery missed".
5. On the customer page, request another attempt. Then mark Delivered or RTO.
6. Show the Results tab.

## Prototype limits (say these openly)
- WhatsApp messages open pre-filled; the seller presses send. No WhatsApp Business API.
- No seller login. Courier booking is manual.
- Data is stored in a local SQLite file. Customer links work only on this computer
  unless the app is deployed (then set "App address" in the sidebar).
