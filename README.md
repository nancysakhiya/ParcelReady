# ParcelReady

A simple order confirmation and delivery follow-up prototype for small online sellers who offer cash on delivery (COD).

**Live demo:** https://parcelready.streamlit.app/

## The problem
When a COD parcel is refused or not collected, it goes back to the seller (RTO, return to origin) and the seller pays for the wasted shipping.

## The idea
Let the buyer check the order before and during delivery, without any upfront payment or app download. The goal is to lower RTO **while keeping or increasing successful deliveries**. This is a hypothesis that still needs testing with real sellers.

## Features
**Seller**
- Create an order with photo, size, colour, amount, address and delivery date
- Open a pre-filled WhatsApp message with the order link
- Record confirmation received by WhatsApp chat or phone
- Approve customer changes, and track dispatch, missed delivery, delivery and RTO
- See successful deliveries, RTO rate, cancellations and estimated loss

**Customer**
- Confirm, change or cancel the order before dispatch
- Ask for another delivery attempt, or decline, after a missed delivery

## Order flow
```
Awaiting reply -> Confirmed -> Dispatched -> Delivered
      |              ^              |
      v              |              v
Change requested ----+       Delivery missed -> Reattempt requested
```
Orders can be cancelled before dispatch, and marked RTO after dispatch.

A buyer who doesn't reply isn't cancelled automatically. The seller can call, chat, or choose to dispatch anyway.

## Metrics
`RTO rate = RTO / (Delivered + RTO)`

Read it together with the number of successful deliveries.

## Tech stack
Python, Streamlit, SQLite and WhatsApp click-to-chat (`wa.me`) links.

## Run locally
```bash
git clone https://github.com/nancysakhiya/parcelready.git
cd parcelready
pip install -r requirements.txt
streamlit run app.py
```
For local testing, set **App address** in the sidebar to `http://localhost:8501`.

## Try the demo
1. Click **Load sample orders** in the sidebar, or create an order.
2. Open an order awaiting reply and click **Preview customer page**.
3. Change the size, then reload the dashboard and click **Approve change**.
4. Click **Mark dispatched**, then **Delivery missed**.
5. Reload the customer page and request another attempt.
6. Mark the order **Delivered** or **RTO**, then open the **Results** tab.

## Project structure
```
app.py                  Screens, order logic and database
requirements.txt        Dependencies
.streamlit/config.toml  Pastel theme
```

## Limitations
- No seller login, so use made-up data only
- Local SQLite storage can be reset on Streamlit Cloud, which breaks old order links
- The seller sends each WhatsApp message manually
- No automatic notifications, so reload the page to see updates
- No button to reject a change request
- No courier integration; reattempts depend on the courier and are arranged manually

## Next steps
- Seller login and a persistent database
- Reject a change with a message to the buyer
- WhatsApp Business API and courier integration
- A pilot comparing RTO and successful deliveries with the seller's current process
