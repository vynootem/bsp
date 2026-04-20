# app/ml_analyzer.py - Machine Learning for Procurement Analysis
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor, IsolationForest
from sklearn.preprocessing import LabelEncoder
from sklearn.cluster import KMeans
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

class ProcurementAnalyzer:
    def __init__(self):
        self.models = {}
        self.encoders = {}
    
    def analyze_pr_timeline(self, df, pr_number):
        """Analyze timeline for a specific PR"""
        pr_data = df[df['PR_NUMBER'] == pr_number].iloc[0] if len(df[df['PR_NUMBER'] == pr_number]) > 0 else None
        
        if pr_data is None:
            return None
        
        # Create timeline events
        timeline = []
        
        # PR Creation
        if pd.notna(pr_data.get('INSERT_DATE')):
            timeline.append({
                'event': 'PR Created',
                'date': pr_data['INSERT_DATE'],
                'description': 'Purchase Requisition created in system'
            })
        
        # PR Release
        if pd.notna(pr_data.get('PR_RELEASE_DATE')):
            timeline.append({
                'event': 'PR Released',
                'date': pr_data['PR_RELEASE_DATE'],
                'description': 'PR approved and released for tendering'
            })
        
        # Enquiry
        if pd.notna(pr_data.get('ENQUIRY_DATE')):
            timeline.append({
                'event': 'Enquiry Sent',
                'date': pr_data['ENQUIRY_DATE'],
                'description': 'Enquiry sent to vendors'
            })
        
        # Quote Opening
        if pd.notna(pr_data.get('QUOT_OPEN_DATE')):
            timeline.append({
                'event': 'Quote Opening',
                'date': pr_data['QUOT_OPEN_DATE'],
                'description': 'Technical and price bids opened'
            })
        
        # Negotiation
        if pd.notna(pr_data.get('NEGO_DATE')):
            timeline.append({
                'event': 'Negotiation',
                'date': pr_data['NEGO_DATE'],
                'description': 'Price negotiation completed'
            })
        
        # PO Release
        if pd.notna(pr_data.get('PO_RELEASE_DATE')):
            timeline.append({
                'event': 'PO Released',
                'date': pr_data['PO_RELEASE_DATE'],
                'description': 'Purchase Order released to vendor'
            })
        
        # PO Dispatch
        if pd.notna(pr_data.get('PO_DESPATCH_DATE')):
            timeline.append({
                'event': 'PO Dispatched',
                'date': pr_data['PO_DESPATCH_DATE'],
                'description': 'Order dispatched to vendor'
            })
        
        return timeline
    
    def calculate_processing_metrics(self, df, pr_number):
        """Calculate processing metrics for a PR"""
        pr_data = df[df['PR_NUMBER'] == pr_number].iloc[0] if len(df[df['PR_NUMBER'] == pr_number]) > 0 else None
        
        if pr_data is None:
            return {}
        
        metrics = {}
        
        # Calculate various durations
        if pd.notna(pr_data.get('PR_RELEASE_DATE')) and pd.notna(pr_data.get('PO_RELEASE_DATE')):
            metrics['total_processing_days'] = (pr_data['PO_RELEASE_DATE'] - pr_data['PR_RELEASE_DATE']).days
        
        if pd.notna(pr_data.get('PR_RELEASE_DATE')) and pd.notna(pr_data.get('QUOT_OPEN_DATE')):
            metrics['time_to_quote'] = (pr_data['QUOT_OPEN_DATE'] - pr_data['PR_RELEASE_DATE']).days
        
        if pd.notna(pr_data.get('QUOT_OPEN_DATE')) and pd.notna(pr_data.get('NEGO_DATE')):
            metrics['negotiation_days'] = (pr_data['NEGO_DATE'] - pr_data['QUOT_OPEN_DATE']).days
        
        if pd.notna(pr_data.get('NEGO_DATE')) and pd.notna(pr_data.get('PO_RELEASE_DATE')):
            metrics['po_processing_days'] = (pr_data['PO_RELEASE_DATE'] - pr_data['NEGO_DATE']).days
        
        # Calculate savings percentage
        if pd.notna(pr_data.get('PR_VALUE')) and pd.notna(pr_data.get('PO_VALUE')) and pr_data['PR_VALUE'] > 0:
            metrics['savings_percent'] = ((pr_data['PR_VALUE'] - pr_data['PO_VALUE']) / pr_data['PR_VALUE']) * 100
            metrics['savings_amount'] = pr_data['PR_VALUE'] - pr_data['PO_VALUE']
        
        return metrics
    
    def detect_anomalies(self, df, pr_number):
        """Detect anomalies in PR processing"""
        pr_data = df[df['PR_NUMBER'] == pr_number].iloc[0] if len(df[df['PR_NUMBER'] == pr_number]) > 0 else None
        
        if pr_data is None:
            return []
        
        anomalies = []
        
        # Check for long processing time
        if pd.notna(pr_data.get('PROCESSING_DAYS')) and pr_data['PROCESSING_DAYS'] > 90:
            anomalies.append({
                'type': 'Long Processing Time',
                'severity': 'High',
                'message': f"PR took {pr_data['PROCESSING_DAYS']} days to process (normal: <30 days)",
                'suggestion': 'Review approval workflow for bottlenecks'
            })
        
        # Check for high savings
        if pd.notna(pr_data.get('SAVINGS_PERCENT')) and pr_data['SAVINGS_PERCENT'] > 30:
            anomalies.append({
                'type': 'High Savings',
                'severity': 'Low',
                'message': f"Achieved {pr_data['SAVINGS_PERCENT']:.1f}% savings on this PR",
                'suggestion': 'Great negotiation! Document best practices for similar items'
            })
        
        # Check for negative savings (over budget)
        if pd.notna(pr_data.get('SAVINGS_PERCENT')) and pr_data['SAVINGS_PERCENT'] < 0:
            anomalies.append({
                'type': 'Budget Overrun',
                'severity': 'High',
                'message': f"Final cost is {-pr_data['SAVINGS_PERCENT']:.1f}% above estimate",
                'suggestion': 'Review estimation process for this item category'
            })
        
        # Check for missing dates
        missing_dates = []
        date_fields = ['PR_RELEASE_DATE', 'QUOT_OPEN_DATE', 'NEGO_DATE', 'PO_RELEASE_DATE']
        for field in date_fields:
            if field in pr_data and pd.isna(pr_data[field]):
                missing_dates.append(field.replace('_DATE', ''))
        
        if missing_dates:
            anomalies.append({
                'type': 'Missing Process Steps',
                'severity': 'Medium',
                'message': f"Missing dates: {', '.join(missing_dates)}",
                'suggestion': 'Ensure all process steps are properly recorded'
            })
        
        return anomalies
    
    def predict_delivery_risk(self, df):
        """Predict delivery risk for pending POs"""
        # Prepare features
        features = []
        
        for _, row in df.iterrows():
            if pd.isna(row.get('PO_RELEASE_DATE')):
                continue
            
            feature = {
                'processing_days': row.get('PROCESSING_DAYS', 30),
                'value': row.get('PO_VALUE', 0),
                'vendor_history': 1,  # Placeholder for vendor performance
                'category_risk': 1    # Placeholder for category risk
            }
            features.append(feature)
        
        # Simple risk scoring
        for i, f in enumerate(features):
            risk_score = 0
            if f['processing_days'] > 60:
                risk_score += 40
            if f['value'] > 10000000:
                risk_score += 30
            risk_score += f['vendor_history'] * 10
            risk_score += f['category_risk'] * 20
            
            features[i]['risk_score'] = min(risk_score, 100)
        
        return features
    
    def find_similar_prs(self, df, pr_number, n=5):
        """Find similar PRs based on description and value"""
        pr_data = df[df['PR_NUMBER'] == pr_number].iloc[0] if len(df[df['PR_NUMBER'] == pr_number]) > 0 else None
        
        if pr_data is None:
            return pd.DataFrame()
        
        similar = []
        
        # Extract keywords from description
        desc = str(pr_data.get('PR_DESC', '')).lower()
        keywords = set(desc.split())
        
        for _, row in df.iterrows():
            if row['PR_NUMBER'] == pr_number:
                continue
            
            row_desc = str(row.get('PR_DESC', '')).lower()
            row_keywords = set(row_desc.split())
            
            # Calculate similarity
            common = keywords.intersection(row_keywords)
            similarity = len(common) / max(len(keywords), 1)
            
            # Value similarity
            value_sim = 1 - abs(row.get('PO_VALUE', 0) - pr_data.get('PO_VALUE', 0)) / max(pr_data.get('PO_VALUE', 1), 1)
            
            total_sim = (similarity * 0.6 + max(value_sim, 0) * 0.4) * 100
            
            if total_sim > 20:
                similar.append({
                    'PR_NUMBER': row['PR_NUMBER'],
                    'Description': row.get('PR_DESC', '')[:100],
                    'Value': row.get('PO_VALUE', 0),
                    'Vendor': row.get('L1_PARTY_NAME', ''),
                    'Similarity': f"{total_sim:.1f}%"
                })
        
        similar_df = pd.DataFrame(similar)
        return similar_df.head(n)
    
    def get_vendor_performance(self, df, vendor_name):
        """Get vendor performance metrics"""
        vendor_prs = df[df['L1_PARTY_NAME'] == vendor_name]
        
        if len(vendor_prs) == 0:
            return {}
        
        metrics = {
            'total_prs': len(vendor_prs),
            'total_value': vendor_prs['PO_VALUE'].sum(),
            'avg_value': vendor_prs['PO_VALUE'].mean(),
            'avg_processing_days': vendor_prs['PROCESSING_DAYS'].mean(),
            'total_savings': vendor_prs['SAVINGS'].sum(),
            'avg_savings_percent': vendor_prs['SAVINGS_PERCENT'].mean(),
            'on_time_delivery': 85  # Placeholder - would need actual delivery data
        }
        
        return metrics