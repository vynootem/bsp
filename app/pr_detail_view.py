# app/pr_detail_view.py - PR Detail View Component
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime
import plotly.express as px

def show_pr_detail(df, pr_number):
    """Display detailed view for a specific PR"""
    
    # Get PR data
    pr_data = df[df['PR_NUMBER'] == pr_number].iloc[0] if len(df[df['PR_NUMBER'] == pr_number]) > 0 else None
    
    if pr_data is None:
        st.error(f"PR {pr_number} not found")
        return
    
    # Back button
    if st.button("← Back to Dashboard"):
        st.session_state.selected_pr = None
        st.session_state.page = "Dashboard"
        st.rerun()
    
    st.markdown(f"# 📄 PR Details: {pr_number}")
    
    # Create tabs for different sections
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📋 Overview", "⏱️ Timeline", "💰 Financial", 
        "📊 Analysis", "🔍 Similar PRs"
    ])
    
    # ============================================
    # TAB 1: OVERVIEW
    # ============================================
    with tab1:
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 📝 Basic Information")
            st.markdown(f"**PR Number:** {pr_data.get('PR_NUMBER', 'N/A')}")
            st.markdown(f"**PO Number:** {pr_data.get('PO_NUMBER', 'N/A')}")
            st.markdown(f"**Description:** {pr_data.get('PR_DESC', 'N/A')}")
            st.markdown(f"**Category:** {pr_data.get('CATEGORY', 'N/A')}")
            st.markdown(f"**Tender Type:** {pr_data.get('TENDER_TYPE', 'N/A')}")
        
        with col2:
            st.markdown("### 🏢 Vendor Information")
            st.markdown(f"**Vendor Name:** {pr_data.get('L1_PARTY_NAME', 'N/A')}")
            st.markdown(f"**Vendor Code:** {pr_data.get('VENDOR_CODE', 'N/A')}")
            st.markdown(f"**Dealing Officer:** {pr_data.get('DEALING_OFFICER', 'N/A')}")
            st.markdown(f"**Fund Center:** {pr_data.get('FUND_CENTER', 'N/A')}")
        
        # Key metrics in columns
        st.markdown("### 📊 Key Metrics")
        m1, m2, m3, m4 = st.columns(4)
        
        with m1:
            est_value = pr_data.get('PR_VALUE', 0)
            st.metric("Estimated Value", f"₹{est_value:,.0f}" if est_value > 0 else "N/A")
        
        with m2:
            final_value = pr_data.get('PO_VALUE', 0)
            st.metric("Final Value", f"₹{final_value:,.0f}" if final_value > 0 else "N/A")
        
        with m3:
            savings = pr_data.get('SAVINGS', 0)
            savings_pct = pr_data.get('SAVINGS_PERCENT', 0)
            delta_color = "normal" if savings >= 0 else "inverse"
            st.metric("Savings", f"₹{savings:,.0f}", delta=f"{savings_pct:.1f}%", delta_color=delta_color)
        
        with m4:
            days = pr_data.get('PROCESSING_DAYS', 0)
            st.metric("Processing Days", f"{days:.0f}" if days > 0 else "N/A")
    
    # ============================================
    # TAB 2: TIMELINE
    # ============================================
    with tab2:
        st.markdown("### ⏱️ PR Processing Timeline")
        
        # Import analyzer
        from ml_analyzer import ProcurementAnalyzer
        analyzer = ProcurementAnalyzer()
        
        timeline = analyzer.analyze_pr_timeline(df, pr_number)
        
        if timeline and len(timeline) > 0:
            # Create timeline visualization
            fig = go.Figure()
            
            dates = [item['date'] for item in timeline if pd.notna(item['date'])]
            events = [item['event'] for item in timeline if pd.notna(item['date'])]
            descriptions = [item['description'] for item in timeline if pd.notna(item['date'])]
            
            if dates:
                fig.add_trace(go.Scatter(
                    x=dates,
                    y=list(range(len(dates))),
                    mode='markers+lines',
                    marker=dict(size=15, symbol='circle', color='#1f3a93'),
                    line=dict(color='#3498db', width=2),
                    text=events,
                    hovertemplate='<b>%{text}</b><br>Date: %{x}<br>%{customdata}<extra></extra>',
                    customdata=descriptions
                ))
                
                fig.update_layout(
                    title="PR Processing Timeline",
                    xaxis_title="Date",
                    yaxis_title="",
                    yaxis=dict(showticklabels=False, showgrid=False),
                    height=400,
                    hovermode='closest'
                )
                
                st.plotly_chart(fig, use_container_width=True)
            
            # Show timeline as table
            st.markdown("### Detailed Timeline Events")
            timeline_df = pd.DataFrame(timeline)
            timeline_df['date'] = timeline_df['date'].dt.strftime('%Y-%m-%d %H:%M:%S')
            st.dataframe(timeline_df, use_container_width=True)
        else:
            st.info("No timeline data available for this PR")
        
        # Processing metrics
        st.markdown("### 📈 Processing Metrics")
        metrics = analyzer.calculate_processing_metrics(df, pr_number)
        
        if metrics:
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Processing Time", f"{metrics.get('total_processing_days', 'N/A')} days")
            with col2:
                st.metric("Time to Quote", f"{metrics.get('time_to_quote', 'N/A')} days")
            with col3:
                st.metric("PO Processing", f"{metrics.get('po_processing_days', 'N/A')} days")
        else:
            st.info("Insufficient data for processing metrics")
    
    # ============================================
    # TAB 3: FINANCIAL ANALYSIS
    # ============================================
    with tab3:
        st.markdown("### 💰 Financial Analysis")
        
        est_val = pr_data.get('PR_VALUE', 0)
        final_val = pr_data.get('PO_VALUE', 0)
        
        if est_val > 0 and final_val > 0:
            # Create gauge chart for savings
            savings_pct = ((est_val - final_val) / est_val) * 100
            
            fig = go.Figure(go.Indicator(
                mode="gauge+number+delta",
                value=savings_pct,
                title={"text": "Savings Percentage"},
                delta={"reference": 0, "increasing": {"color": "green"}},
                gauge={
                    "axis": {"range": [-50, 50]},
                    "bar": {"color": "green" if savings_pct >= 0 else "red"},
                    "steps": [
                        {"range": [-50, -20], "color": "darkred"},
                        {"range": [-20, 0], "color": "red"},
                        {"range": [0, 10], "color": "lightgreen"},
                        {"range": [10, 30], "color": "green"},
                        {"range": [30, 50], "color": "darkgreen"}
                    ],
                    "threshold": {
                        "line": {"color": "black", "width": 4},
                        "thickness": 0.75,
                        "value": savings_pct
                    }
                }
            ))
            fig.update_layout(height=300)
            st.plotly_chart(fig, use_container_width=True)
        
        # Comparison chart
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### Estimated vs Actual")
            compare_df = pd.DataFrame({
                'Type': ['Estimated', 'Actual'],
                'Amount': [est_val, final_val]
            })
            fig = px.bar(compare_df, x='Type', y='Amount', 
                        title="Cost Comparison",
                        color='Type', color_discrete_sequence=['#e74c3c', '#27ae60'])
            fig.update_layout(height=300)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.markdown("### Category Average Comparison")
            if 'CATEGORY' in pr_data and pd.notna(pr_data['CATEGORY']):
                category_avg = df[df['CATEGORY'] == pr_data['CATEGORY']]['PO_VALUE'].mean()
                if category_avg > 0:
                    compare_cat_df = pd.DataFrame({
                        'Type': ['This PR', f'Avg {pr_data["CATEGORY"]}'],
                        'Amount': [final_val, category_avg]
                    })
                    fig = px.bar(compare_cat_df, x='Type', y='Amount',
                                title="Category Comparison",
                                color='Type', color_discrete_sequence=['#3498db', '#95a5a6'])
                    fig.update_layout(height=300)
                    st.plotly_chart(fig, use_container_width=True)
    
    # ============================================
    # TAB 4: ANALYSIS & FEEDBACK
    # ============================================
    with tab4:
        st.markdown("### 📊 PR Analysis & Feedback")
        
        from ml_analyzer import ProcurementAnalyzer
        analyzer = ProcurementAnalyzer()
        
        # Anomaly detection
        st.markdown("#### ⚠️ Anomaly Detection")
        anomalies = analyzer.detect_anomalies(df, pr_number)
        
        if anomalies:
            for anomaly in anomalies:
                if anomaly['severity'] == 'High':
                    st.error(f"**{anomaly['type']}** - {anomaly['message']}")
                    st.info(f"💡 **Suggestion:** {anomaly['suggestion']}")
                elif anomaly['severity'] == 'Medium':
                    st.warning(f"**{anomaly['type']}** - {anomaly['message']}")
                    st.info(f"💡 **Suggestion:** {anomaly['suggestion']}")
                else:
                    st.success(f"**{anomaly['type']}** - {anomaly['message']}")
                    st.info(f"💡 **Suggestion:** {anomaly['suggestion']}")
        else:
            st.success("✅ No anomalies detected. This PR processed normally.")
        
        # Vendor performance
        st.markdown("#### 🏢 Vendor Performance Analysis")
        vendor_name = pr_data.get('L1_PARTY_NAME')
        if pd.notna(vendor_name):
            vendor_metrics = analyzer.get_vendor_performance(df, vendor_name)
            if vendor_metrics:
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Total PRs with Vendor", vendor_metrics.get('total_prs', 0))
                with col2:
                    st.metric("Total Value", f"₹{vendor_metrics.get('total_value', 0)/100000:.1f}L")
                with col3:
                    st.metric("Avg Savings %", f"{vendor_metrics.get('avg_savings_percent', 0):.1f}%")
                with col4:
                    st.metric("On-Time Delivery", f"{vendor_metrics.get('on_time_delivery', 85)}%")
        
        # Overall assessment
        st.markdown("#### 📝 Overall Assessment")
        
        assessment = []
        
        if pr_data.get('PROCESSING_DAYS', 0) < 30:
            assessment.append("✅ **Efficient processing** - PR completed in less than 30 days")
        elif pr_data.get('PROCESSING_DAYS', 0) < 60:
            assessment.append("⚠️ **Moderate processing time** - Consider streamlining approval workflow")
        else:
            assessment.append("❌ **Slow processing** - Review bottlenecks in approval chain")
        
        if pr_data.get('SAVINGS_PERCENT', 0) > 10:
            assessment.append("✅ **Excellent cost savings** - Great negotiation results")
        elif pr_data.get('SAVINGS_PERCENT', 0) > 0:
            assessment.append("✅ **Positive savings** - Good cost control")
        else:
            assessment.append("⚠️ **Cost overrun** - Review estimation process")
        
        if pr_data.get('TENDER_TYPE') in ['Proprietary', 'Single Tender']:
            assessment.append("⚠️ **Single source procurement** - Consider competitive bidding for better pricing")
        
        for item in assessment:
            st.markdown(item)
        
        # Recommendations
        st.markdown("#### 💡 Recommendations")
        
        if pr_data.get('PROCESSING_DAYS', 0) > 60:
            st.info("🔹 **Recommendation:** Set up automated reminders for pending approvals")
        
        if pr_data.get('SAVINGS_PERCENT', 0) < 0:
            st.info("🔹 **Recommendation:** Update cost estimates based on actual market rates")
        
        if pr_data.get('TENDER_TYPE') in ['Proprietary', 'Single Tender'] and pr_data.get('PO_VALUE', 0) > 5000000:
            st.info("🔹 **Recommendation:** Explore alternative vendors for high-value single source items")
        
        if pd.isna(pr_data.get('NEGO_DATE')):
            st.info("🔹 **Recommendation:** Ensure negotiation step is properly recorded in system")
    
    # ============================================
    # TAB 5: SIMILAR PRs
    # ============================================
    with tab5:
        st.markdown("### 🔍 Similar Purchase Requisitions")
        
        from ml_analyzer import ProcurementAnalyzer
        analyzer = ProcurementAnalyzer()
        
        similar_prs = analyzer.find_similar_prs(df, pr_number, n=10)
        
        if len(similar_prs) > 0:
            st.markdown(f"Found {len(similar_prs)} similar PRs based on description and value")
            
            # Format for display
            display_similar = similar_prs.copy()
            if 'Value' in display_similar.columns:
                display_similar['Value'] = display_similar['Value'].apply(lambda x: f"₹{x:,.0f}" if x > 0 else "N/A")
            
            st.dataframe(display_similar, use_container_width=True)
            
            # Add clickable links
            st.markdown("**Click on any PR number to view details:**")
            for _, row in similar_prs.iterrows():
                if st.button(f"📄 View {row['PR_NUMBER']}", key=f"view_{row['PR_NUMBER']}"):
                    st.session_state.selected_pr = row['PR_NUMBER']
                    st.rerun()
        else:
            st.info("No similar PRs found")