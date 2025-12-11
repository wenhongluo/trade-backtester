import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from logic import run_backtest

st.set_page_config(page_title="Trade Backtester", layout="wide")

st.title("📈 Stock Trade Backtester")
st.markdown("Simulate a **Buy & Hold** trade with a Target Profit or Time Limit.")

# --- Sidebar Inputs ---
with st.sidebar:
    st.header("Trade Settings")
    symbol = st.text_input("Stock Symbol", value="AAPL").upper()
    entry_date = st.date_input("Entry Date", value=pd.to_datetime("2023-01-03"))
    target_percent = st.number_input("Target Profit (%)", value=15.0, step=0.5)
    max_hold_days = st.number_input("Max Hold Days", value=365, step=5)
    
    run_btn = st.button("Run Backtest", type="primary")

# --- Main Logic ---
if run_btn:
    with st.spinner(f"Simulating trade for {symbol}..."):
        result = run_backtest(
            symbol=symbol,
            entry_date_str=entry_date.strftime("%Y-%m-%d"),
            target_percent=target_percent,
            max_hold_days=int(max_hold_days)
        )
    
    if "error" in result:
        st.error(f"Error: {result['error']}")
    else:
        # --- Metrics Row ---
        col1, col2, col3, col4, col5 = st.columns(5)
        
        is_success = result['success']
        color = "green" if result['pnl_percent'] > 0 else "red"
        
        col1.metric("Outcome", result['reason'], delta_color="off")
        col2.metric("Entry Price", f"${result['entry_price']:.2f}")
        col3.metric("Exit Price", f"${result['exit_price']:.2f}")
        col4.metric("PnL (%)", f"{result['pnl_percent']}%", delta=f"{result['pnl_percent']}%")
        col5.metric("Duration", f"{result['days_held']} Days")

        # --- Chart ---
        st.subheader("Trade Visualization")
        
        plot_data = result['plot_data']
        dates = pd.to_datetime(plot_data['dates'])
        closes = plot_data['closes']
        
        fig = go.Figure()
        
        # Price Line
        fig.add_trace(go.Scatter(x=dates, y=closes, mode='lines', name='Close Price'))
        
        # Entry Marker
        fig.add_trace(go.Scatter(
            x=[pd.to_datetime(result['entry_date'])], 
            y=[result['entry_price']],
            mode='markers', marker=dict(color='blue', size=12), name='Entry'
        ))
        
        # Exit Marker
        fig.add_trace(go.Scatter(
            x=[pd.to_datetime(result['exit_date'])], 
            y=[result['exit_price']],
            mode='markers', marker=dict(color='orange', size=12), name='Exit'
        ))
        
        # Target Line
        fig.add_hline(y=result['target_price'], line_dash="dash", line_color="green", annotation_text=f"Target: ${result['target_price']:.2f}")

        fig.update_layout(template="plotly_dark", height=600)
        st.plotly_chart(fig, use_container_width=True)

        # --- Details ---
        with st.expander("See Trade Details"):
            st.json(result)
