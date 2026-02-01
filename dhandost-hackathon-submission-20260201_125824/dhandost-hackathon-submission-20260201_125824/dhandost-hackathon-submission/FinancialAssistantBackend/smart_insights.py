"""
Smart Insights Engine for DhanDost Financial Assistant
Implements intelligent spending pattern analysis and personalized recommendations

Based on research from Financial_Assistant_Agent_Research_Document.md
"""

import json
from datetime import datetime, timedelta
from decimal import Decimal
from collections import defaultdict
from typing import List, Dict, Any, Optional
import math


class SmartInsightsEngine:
    """
    Intelligent insights engine that analyzes spending patterns,
    detects anomalies, and provides personalized recommendations.
    """
    
    def __init__(self):
        # Configuration
        self.min_transactions_for_analysis = 5
        self.anomaly_std_threshold = 2.5
        self.budget_warning_threshold = 75  # percentage
        self.budget_critical_threshold = 100  # percentage
        self.low_savings_threshold = 10  # percentage
        self.healthy_savings_threshold = 20  # percentage
        
    def analyze(
        self,
        transactions: List[Dict],
        budgets: List[Dict],
        user_profile: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Main analysis function that generates comprehensive insights.
        
        Args:
            transactions: List of user transactions
            budgets: List of user budgets
            user_profile: Optional user profile settings
            
        Returns:
            Dict containing insights, scores, and recommendations
        """
        # Initialize results
        insights = []
        
        # Calculate basic metrics
        metrics = self._calculate_metrics(transactions)
        
        # Generate different types of insights
        insights.extend(self._analyze_savings_rate(metrics))
        insights.extend(self._analyze_budget_status(transactions, budgets))
        insights.extend(self._detect_spending_anomalies(transactions, metrics))
        insights.extend(self._analyze_spending_patterns(transactions))
        insights.extend(self._analyze_category_trends(transactions))
        insights.extend(self._analyze_recurring_expenses(transactions))
        insights.extend(self._generate_optimization_recommendations(transactions, metrics))
        
        # Calculate financial health score
        health_score = self._calculate_health_score(metrics, budgets, transactions)
        
        # Sort insights by priority
        priority_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
        insights.sort(key=lambda x: priority_order.get(x.get('priority', 'low'), 3))
        
        return {
            'insights': insights,
            'health_score': health_score,
            'metrics': metrics,
            'summary': self._generate_summary(metrics, budgets),
            'recommendations': self._generate_action_plan(insights, metrics)
        }
    
    def _calculate_metrics(self, transactions: List[Dict]) -> Dict:
        """Calculate comprehensive financial metrics."""
        if not transactions:
            return {
                'total_income': 0,
                'total_expenses': 0,
                'net_savings': 0,
                'savings_rate': 0,
                'avg_transaction': 0,
                'expense_std': 0,
                'transaction_count': 0,
                'category_totals': {},
                'daily_avg_expense': 0,
                'weekly_avg_expense': 0,
                'monthly_avg_expense': 0
            }
        
        # Basic totals
        total_income = sum(
            float(t.get('amount', 0)) 
            for t in transactions 
            if t.get('transaction_type') == 'income'
        )
        total_expenses = sum(
            float(t.get('amount', 0)) 
            for t in transactions 
            if t.get('transaction_type') == 'expense'
        )
        
        # Expense statistics
        expense_amounts = [
            float(t.get('amount', 0)) 
            for t in transactions 
            if t.get('transaction_type') == 'expense'
        ]
        
        avg_expense = sum(expense_amounts) / len(expense_amounts) if expense_amounts else 0
        variance = sum((x - avg_expense) ** 2 for x in expense_amounts) / len(expense_amounts) if expense_amounts else 0
        expense_std = math.sqrt(variance)
        
        # Category breakdown
        category_totals = defaultdict(float)
        for t in transactions:
            if t.get('transaction_type') == 'expense':
                category_totals[t.get('category', 'other')] += float(t.get('amount', 0))
        
        # Time-based averages
        dates = [t.get('date', '')[:10] for t in transactions if t.get('transaction_type') == 'expense']
        unique_dates = set(dates)
        days_span = len(unique_dates) or 1
        
        daily_avg = total_expenses / days_span if days_span > 0 else 0
        weekly_avg = daily_avg * 7
        monthly_avg = daily_avg * 30
        
        return {
            'total_income': round(total_income, 2),
            'total_expenses': round(total_expenses, 2),
            'net_savings': round(total_income - total_expenses, 2),
            'savings_rate': round((total_income - total_expenses) / total_income * 100, 2) if total_income > 0 else 0,
            'avg_transaction': round(avg_expense, 2),
            'expense_std': round(expense_std, 2),
            'transaction_count': len(transactions),
            'category_totals': dict(category_totals),
            'daily_avg_expense': round(daily_avg, 2),
            'weekly_avg_expense': round(weekly_avg, 2),
            'monthly_avg_expense': round(monthly_avg, 2)
        }
    
    def _analyze_savings_rate(self, metrics: Dict) -> List[Dict]:
        """Analyze savings rate and generate insights."""
        insights = []
        savings_rate = metrics.get('savings_rate', 0)
        
        if savings_rate < 0:
            insights.append({
                'id': 'negative_savings',
                'type': 'alert',
                'category': 'savings',
                'title': '⚠️ Spending Exceeds Income',
                'message': f'You are spending {abs(savings_rate):.1f}% more than you earn. This is unsustainable and could lead to debt.',
                'priority': 'critical',
                'action': 'Review all expenses and identify areas to cut back immediately',
                'impact_score': 10
            })
        elif savings_rate < self.low_savings_threshold:
            insights.append({
                'id': 'low_savings',
                'type': 'warning',
                'category': 'savings',
                'title': '📉 Low Savings Rate',
                'message': f'Your savings rate of {savings_rate:.1f}% is below the recommended 20%. Building an emergency fund will be challenging at this rate.',
                'priority': 'high',
                'action': 'Target reducing expenses by 10% to improve savings',
                'impact_score': 7
            })
        elif savings_rate >= self.healthy_savings_threshold and savings_rate < 30:
            insights.append({
                'id': 'good_savings',
                'type': 'positive',
                'category': 'savings',
                'title': '✅ Healthy Savings Rate',
                'message': f'Your savings rate of {savings_rate:.1f}% meets the recommended 20% benchmark. Great financial discipline!',
                'priority': 'low',
                'action': 'Consider investing surplus in mutual funds or stocks',
                'impact_score': 2
            })
        elif savings_rate >= 30:
            insights.append({
                'id': 'excellent_savings',
                'type': 'positive',
                'category': 'savings',
                'title': '🌟 Excellent Savings Rate!',
                'message': f'Your savings rate of {savings_rate:.1f}% is exceptional! You\'re building wealth effectively.',
                'priority': 'low',
                'action': 'Consider diversifying investments for long-term growth',
                'impact_score': 1
            })
        
        return insights
    
    def _analyze_budget_status(self, transactions: List[Dict], budgets: List[Dict]) -> List[Dict]:
        """Analyze budget utilization and generate alerts."""
        insights = []
        
        for budget in budgets:
            category = budget.get('category', '')
            budget_amount = float(budget.get('amount', 0))
            
            if budget_amount <= 0:
                continue
            
            # Calculate actual spending in this category
            category_spending = sum(
                float(t.get('amount', 0))
                for t in transactions
                if t.get('category') == category and t.get('transaction_type') == 'expense'
            )
            
            percentage = (category_spending / budget_amount) * 100
            remaining = budget_amount - category_spending
            
            if percentage >= self.budget_critical_threshold:
                # Budget exceeded
                overspent = category_spending - budget_amount
                insights.append({
                    'id': f'budget_exceeded_{category}',
                    'type': 'alert',
                    'category': 'budget',
                    'title': f'🚨 {category.title()} Budget Exceeded',
                    'message': f'You\'ve spent ₹{category_spending:,.0f} of your ₹{budget_amount:,.0f} budget ({percentage:.0f}%). Over by ₹{overspent:,.0f}.',
                    'priority': 'critical',
                    'action': f'Pause all {category} spending until next month',
                    'impact_score': 9,
                    'data': {
                        'category': category,
                        'budget': budget_amount,
                        'spent': category_spending,
                        'overspent': overspent
                    }
                })
            elif percentage >= self.budget_warning_threshold:
                # Budget warning
                insights.append({
                    'id': f'budget_warning_{category}',
                    'type': 'warning',
                    'category': 'budget',
                    'title': f'⚠️ {category.title()} Budget Alert',
                    'message': f'{percentage:.0f}% of your {category} budget used. Only ₹{remaining:,.0f} remaining.',
                    'priority': 'medium',
                    'action': f'Limit {category} spending to ₹{remaining/10:.0f}/day for the rest of the month',
                    'impact_score': 5,
                    'data': {
                        'category': category,
                        'budget': budget_amount,
                        'spent': category_spending,
                        'remaining': remaining
                    }
                })
        
        return insights
    
    def _detect_spending_anomalies(self, transactions: List[Dict], metrics: Dict) -> List[Dict]:
        """Detect unusual transactions using statistical analysis."""
        insights = []
        
        avg_expense = metrics.get('avg_transaction', 0)
        std_expense = metrics.get('expense_std', 0)
        
        if std_expense <= 0:
            return insights
        
        # Find anomalous transactions
        anomalies = []
        for t in transactions:
            if t.get('transaction_type') != 'expense':
                continue
            
            amount = float(t.get('amount', 0))
            z_score = (amount - avg_expense) / std_expense if std_expense > 0 else 0
            
            if abs(z_score) > self.anomaly_std_threshold:
                anomalies.append({
                    'transaction': t,
                    'z_score': z_score,
                    'amount': amount
                })
        
        if anomalies:
            # Sort by z-score (most unusual first)
            anomalies.sort(key=lambda x: abs(x['z_score']), reverse=True)
            
            for anomaly in anomalies[:3]:  # Top 3 anomalies
                t = anomaly['transaction']
                amount = anomaly['amount']
                
                insights.append({
                    'id': f'anomaly_{t.get("transaction_id", "")}',
                    'type': 'info',
                    'category': 'anomaly',
                    'title': '🔍 Unusual Transaction Detected',
                    'message': f'₹{amount:,.0f} at {t.get("merchant", "Unknown")} is {anomaly["z_score"]:.1f}x above your typical spending. Review if this was intentional.',
                    'priority': 'medium',
                    'action': 'Verify this transaction and check for fraud',
                    'impact_score': 4,
                    'data': {
                        'transaction_id': t.get('transaction_id'),
                        'amount': amount,
                        'merchant': t.get('merchant'),
                        'z_score': anomaly['z_score']
                    }
                })
        
        return insights
    
    def _analyze_spending_patterns(self, transactions: List[Dict]) -> List[Dict]:
        """Analyze temporal spending patterns."""
        insights = []
        
        if len(transactions) < self.min_transactions_for_analysis:
            return insights
        
        # Group by day of week
        day_spending = defaultdict(list)
        for t in transactions:
            if t.get('transaction_type') != 'expense':
                continue
            try:
                date = datetime.fromisoformat(t.get('date', '')[:10])
                day_name = date.strftime('%A')
                day_spending[day_name].append(float(t.get('amount', 0)))
            except:
                pass
        
        # Find highest spending day
        if day_spending:
            avg_by_day = {day: sum(amounts)/len(amounts) for day, amounts in day_spending.items()}
            max_day = max(avg_by_day, key=avg_by_day.get)
            overall_avg = sum(sum(amounts) for amounts in day_spending.values()) / sum(len(amounts) for amounts in day_spending.values())
            
            if avg_by_day[max_day] > overall_avg * 1.3:  # 30% above average
                insights.append({
                    'id': 'high_spending_day',
                    'type': 'info',
                    'category': 'pattern',
                    'title': f'📅 {max_day} Spending Pattern',
                    'message': f'You tend to spend 30%+ more on {max_day}s (avg ₹{avg_by_day[max_day]:,.0f}) than other days (avg ₹{overall_avg:,.0f}). This might be your "reward day".',
                    'priority': 'low',
                    'action': f'Set a {max_day} spending limit or plan activities in advance',
                    'impact_score': 2
                })
        
        # Analyze time of day patterns (if timestamp available)
        # TODO: Add hour-based analysis when timestamps are available
        
        return insights
    
    def _analyze_category_trends(self, transactions: List[Dict]) -> List[Dict]:
        """Analyze category spending trends over time."""
        insights = []
        
        if len(transactions) < self.min_transactions_for_analysis:
            return insights
        
        # Group transactions by month and category
        monthly_category = defaultdict(lambda: defaultdict(float))
        
        for t in transactions:
            if t.get('transaction_type') != 'expense':
                continue
            try:
                month_key = t.get('date', '')[:7]  # YYYY-MM
                category = t.get('category', 'other')
                monthly_category[month_key][category] += float(t.get('amount', 0))
            except:
                pass
        
        if len(monthly_category) < 2:
            return insights
        
        # Get the two most recent months
        months = sorted(monthly_category.keys())
        if len(months) >= 2:
            current_month = months[-1]
            prev_month = months[-2]
            
            current_total = sum(monthly_category[current_month].values())
            prev_total = sum(monthly_category[prev_month].values())
            
            # Check for significant changes by category
            for category in set(list(monthly_category[current_month].keys()) + list(monthly_category[prev_month].keys())):
                current_spending = monthly_category[current_month].get(category, 0)
                prev_spending = monthly_category[prev_month].get(category, 0)
                
                if prev_spending > 0:
                    change_pct = ((current_spending - prev_spending) / prev_spending) * 100
                    
                    if change_pct > 50:  # 50%+ increase
                        insights.append({
                            'id': f'category_spike_{category}',
                            'type': 'warning',
                            'category': 'trend',
                            'title': f'📈 {category.title()} Spending Surge',
                            'message': f'Your {category} spending increased by {change_pct:.0f}% compared to last month (₹{current_spending:,.0f} vs ₹{prev_spending:,.0f}).',
                            'priority': 'medium',
                            'action': f'Review recent {category} purchases and identify what changed',
                            'impact_score': 5
                        })
                    elif change_pct < -30:  # 30%+ decrease
                        insights.append({
                            'id': f'category_savings_{category}',
                            'type': 'positive',
                            'category': 'trend',
                            'title': f'✅ {category.title()} Spending Down',
                            'message': f'Great job! Your {category} spending decreased by {abs(change_pct):.0f}% compared to last month.',
                            'priority': 'low',
                            'action': 'Keep up the good work!',
                            'impact_score': 1
                        })
        
        return insights
    
    def _analyze_recurring_expenses(self, transactions: List[Dict]) -> List[Dict]:
        """Identify recurring expenses and subscription creep."""
        insights = []
        
        # Group by merchant to find recurring payments
        merchant_transactions = defaultdict(list)
        for t in transactions:
            if t.get('transaction_type') != 'expense':
                continue
            merchant = t.get('merchant', 'Unknown')
            if merchant:
                merchant_transactions[merchant].append(t)
        
        # Find merchants with multiple similar transactions
        recurring_candidates = []
        for merchant, txns in merchant_transactions.items():
            if len(txns) >= 2:
                amounts = [float(t.get('amount', 0)) for t in txns]
                avg_amount = sum(amounts) / len(amounts)
                
                # Check if amounts are similar (within 10%)
                if all(abs(a - avg_amount) / avg_amount < 0.1 for a in amounts if avg_amount > 0):
                    recurring_candidates.append({
                        'merchant': merchant,
                        'avg_amount': avg_amount,
                        'count': len(txns)
                    })
        
        # Calculate total recurring expenses
        total_recurring = sum(r['avg_amount'] for r in recurring_candidates)
        
        if total_recurring > 0 and len(recurring_candidates) >= 3:
            merchants_list = ', '.join([r['merchant'] for r in recurring_candidates[:5]])
            insights.append({
                'id': 'subscription_review',
                'type': 'info',
                'category': 'optimization',
                'title': '🔄 Subscription Review Recommended',
                'message': f'You have approximately ₹{total_recurring:,.0f}/month in recurring expenses across {len(recurring_candidates)} merchants ({merchants_list}...).',
                'priority': 'medium',
                'action': 'Review each subscription and cancel unused ones. Most people save 10-20% by doing this monthly.',
                'impact_score': 4
            })
        
        return insights
    
    def _generate_optimization_recommendations(self, transactions: List[Dict], metrics: Dict) -> List[Dict]:
        """Generate smart optimization recommendations."""
        insights = []
        
        category_totals = metrics.get('category_totals', {})
        total_expenses = metrics.get('total_expenses', 0)
        
        if total_expenses <= 0:
            return insights
        
        # Find top spending category that's not essential
        discretionary_categories = ['entertainment', 'dining', 'shopping', 'personal_care']
        discretionary_spending = {
            cat: amount 
            for cat, amount in category_totals.items() 
            if cat in discretionary_categories
        }
        
        if discretionary_spending:
            total_discretionary = sum(discretionary_spending.values())
            discretionary_pct = (total_discretionary / total_expenses) * 100
            
            if discretionary_pct > 30:
                top_discretionary = max(discretionary_spending, key=discretionary_spending.get)
                insights.append({
                    'id': 'reduce_discretionary',
                    'type': 'info',
                    'category': 'optimization',
                    'title': '💡 Savings Opportunity',
                    'message': f'{discretionary_pct:.0f}% of your spending is discretionary. Reducing {top_discretionary} by 20% could save you ₹{discretionary_spending[top_discretionary]*0.2:,.0f}/month.',
                    'priority': 'medium',
                    'action': f'Set a weekly limit for {top_discretionary} spending',
                    'impact_score': 3
                })
        
        # 50/30/20 rule check
        needs_pct = sum(
            category_totals.get(cat, 0) 
            for cat in ['housing', 'utilities', 'groceries', 'transportation', 'healthcare']
        ) / total_expenses * 100 if total_expenses > 0 else 0
        
        wants_pct = sum(
            category_totals.get(cat, 0) 
            for cat in ['entertainment', 'dining', 'shopping', 'personal_care', 'subscriptions']
        ) / total_expenses * 100 if total_expenses > 0 else 0
        
        if wants_pct > 35:
            insights.append({
                'id': 'budget_balance',
                'type': 'info',
                'category': 'optimization',
                'title': '⚖️ Budget Balance Tip',
                'message': f'Your "wants" spending ({wants_pct:.0f}%) exceeds the recommended 30% from the 50/30/20 rule. Your "needs" are {needs_pct:.0f}% of expenses.',
                'priority': 'low',
                'action': 'Review where you can shift spending from wants to savings',
                'impact_score': 2
            })
        
        return insights
    
    def _calculate_health_score(self, metrics: Dict, budgets: List[Dict], transactions: List[Dict]) -> int:
        """Calculate overall financial health score (0-100)."""
        score = 50  # Base score
        
        savings_rate = metrics.get('savings_rate', 0)
        
        # Savings rate impact (up to ±30 points)
        if savings_rate >= 30:
            score += 30
        elif savings_rate >= 20:
            score += 20
        elif savings_rate >= 10:
            score += 10
        elif savings_rate >= 0:
            score += 0
        else:  # Negative savings
            score -= 20
        
        # Budget adherence impact (up to ±20 points)
        if budgets:
            exceeded_count = 0
            for budget in budgets:
                category = budget.get('category', '')
                budget_amount = float(budget.get('amount', 0))
                spent = sum(
                    float(t.get('amount', 0))
                    for t in transactions
                    if t.get('category') == category and t.get('transaction_type') == 'expense'
                )
                if budget_amount > 0 and spent > budget_amount:
                    exceeded_count += 1
            
            if exceeded_count == 0:
                score += 20
            elif exceeded_count <= 1:
                score += 10
            else:
                score -= exceeded_count * 5
        
        # Transaction consistency bonus (up to 10 points)
        if len(transactions) >= 10:
            score += 10
        elif len(transactions) >= 5:
            score += 5
        
        return max(0, min(100, score))
    
    def _generate_summary(self, metrics: Dict, budgets: List[Dict]) -> Dict:
        """Generate a summary of financial status."""
        return {
            'total_income': metrics.get('total_income', 0),
            'total_expenses': metrics.get('total_expenses', 0),
            'net_savings': metrics.get('net_savings', 0),
            'savings_rate': metrics.get('savings_rate', 0),
            'daily_avg_expense': metrics.get('daily_avg_expense', 0),
            'budgets_exceeded': 0,  # Will be calculated
            'total_budgets': len(budgets),
            'transaction_count': metrics.get('transaction_count', 0)
        }
    
    def _generate_action_plan(self, insights: List[Dict], metrics: Dict) -> List[str]:
        """Generate an actionable improvement plan."""
        actions = []
        
        # Get top 3 high-priority insights
        high_priority = [i for i in insights if i.get('priority') in ['critical', 'high', 'medium']][:3]
        
        for insight in high_priority:
            if insight.get('action'):
                actions.append(insight['action'])
        
        # Add generic recommendations if needed
        if len(actions) < 3:
            savings_rate = metrics.get('savings_rate', 0)
            if savings_rate < 20:
                actions.append('Set up automatic transfers to savings on payday')
            if savings_rate < 10:
                actions.append('Track every expense for the next week to identify leaks')
        
        return actions


# Utility function to convert response to JSON-serializable format
def json_serializable(data):
    """Convert Decimal and other non-serializable types."""
    import json
    
    class DecimalEncoder(json.JSONEncoder):
        def default(self, obj):
            if isinstance(obj, Decimal):
                return float(obj)
            return super().default(obj)
    
    return json.loads(json.dumps(data, cls=DecimalEncoder))
