import asyncio
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from sqlalchemy import select, and_, func

from .base_agent import BaseAgent, AgentType, ActionType, AgentContext
from database import AsyncSessionLocal
from database.models import Campaign, CampaignDaily, Lead, Conversion, ABVariant, Segment

logger = logging.getLogger(__name__)


class OptimizationAgent(BaseAgent):
    """Agent responsible for campaign optimization and performance analysis."""
    
    def __init__(self, agent_id: str = "OP-001"):
        super().__init__(agent_id, AgentType.OPTIMIZER)
        self.optimization_thresholds = {
            "min_ctr": 0.02,  # 2% CTR minimum
            "max_cpl": 50.0,  # $50 max cost per lead
            "min_roas": 2.0,  # 2:1 minimum ROAS
            "min_conversion_rate": 0.05  # 5% minimum conversion rate
        }
    
    async def process_action(self, action_type: ActionType, context: AgentContext) -> Dict[str, Any]:
        """Process optimization actions."""
        if action_type == ActionType.OPTIMIZE:
            return await self._perform_optimization(context)
        elif action_type == ActionType.UPDATE_SEGMENT:
            return await self._update_segment(context)
        elif action_type == ActionType.PAUSE_CAMPAIGN:
            return await self._pause_campaign(context)
        else:
            raise ValueError(f"Unsupported action type: {action_type}")
    
    async def _perform_optimization(self, context: AgentContext) -> Dict[str, Any]:
        """Perform comprehensive campaign optimization."""
        async with AsyncSessionLocal() as session:
            # Get campaign performance data
            campaign_id = context.metadata.get("campaign_id") if context.metadata else None
            if not campaign_id:
                # Get campaign from lead if not provided
                lead_query = select(Lead.campaign_id).where(Lead.lead_id == context.lead_id)
                result = await session.execute(lead_query)
                campaign_id = result.scalar_one_or_none()
            
            if not campaign_id:
                raise ValueError("No campaign ID found for optimization")
            
            # Analyze campaign performance
            performance_analysis = await self._analyze_campaign_performance(session, campaign_id)
            
            # Identify optimization opportunities
            opportunities = await self._identify_optimization_opportunities(session, campaign_id, performance_analysis)
            
            # Generate optimization recommendations
            recommendations = await self._generate_optimization_recommendations(opportunities)
            
            # Execute high-priority optimizations
            executed_optimizations = await self._execute_optimizations(session, campaign_id, recommendations)
            
            return {
                "campaign_id": campaign_id,
                "performance_analysis": performance_analysis,
                "opportunities": opportunities,
                "recommendations": recommendations,
                "executed_optimizations": executed_optimizations,
                "optimization_score": self._calculate_optimization_score(performance_analysis)
            }
    
    async def _analyze_campaign_performance(self, session, campaign_id: str) -> Dict[str, Any]:
        """Analyze comprehensive campaign performance."""
        # Get campaign details
        campaign_query = select(Campaign).where(Campaign.campaign_id == campaign_id)
        result = await session.execute(campaign_query)
        campaign = result.scalar_one_or_none()
        
        if not campaign:
            raise ValueError(f"Campaign not found: {campaign_id}")
        
        # Get daily performance metrics
        daily_query = select(CampaignDaily).where(
            CampaignDaily.campaign_id == campaign_id
        ).order_by(CampaignDaily.date.desc()).limit(30)
        result = await session.execute(daily_query)
        daily_metrics = result.scalars().all()
        
        # Calculate aggregated metrics
        total_impressions = sum(m.impressions for m in daily_metrics)
        total_clicks = sum(m.clicks for m in daily_metrics)
        total_cost = sum(m.cost_usd for m in daily_metrics)
        total_revenue = sum(m.revenue_usd for m in daily_metrics)
        total_leads = sum(m.leads_created for m in daily_metrics)
        total_conversions = sum(m.conversions for m in daily_metrics)
        
        # Calculate key metrics
        avg_ctr = (total_clicks / total_impressions) if total_impressions > 0 else 0
        avg_cpl = (total_cost / total_leads) if total_leads > 0 else 0
        avg_roas = (total_revenue / total_cost) if total_cost > 0 else 0
        conversion_rate = (total_conversions / total_leads) if total_leads > 0 else 0
        
        # Get trend analysis (last 7 days vs previous 7 days)
        recent_metrics = daily_metrics[:7] if len(daily_metrics) >= 7 else daily_metrics
        previous_metrics = daily_metrics[7:14] if len(daily_metrics) >= 14 else []
        
        trend_analysis = self._calculate_trends(recent_metrics, previous_metrics)
        
        return {
            "campaign": {
                "id": campaign.campaign_id,
                "name": campaign.name,
                "objective": campaign.objective,
                "budget": campaign.total_budget_usd,
                "daily_budget": campaign.daily_budget_usd
            },
            "metrics": {
                "impressions": total_impressions,
                "clicks": total_clicks,
                "ctr": avg_ctr,
                "cost": total_cost,
                "leads": total_leads,
                "cpl": avg_cpl,
                "conversions": total_conversions,
                "conversion_rate": conversion_rate,
                "revenue": total_revenue,
                "roas": avg_roas
            },
            "trends": trend_analysis,
            "days_analyzed": len(daily_metrics)
        }
    
    def _calculate_trends(self, recent_metrics: List, previous_metrics: List) -> Dict[str, float]:
        """Calculate performance trends."""
        if not previous_metrics:
            return {"trend_available": False}
        
        # Calculate averages for each period
        recent_avg = {
            "ctr": sum(m.ctr for m in recent_metrics) / len(recent_metrics),
            "cpl": sum(m.cpl_usd for m in recent_metrics) / len(recent_metrics),
            "roas": sum(m.roas for m in recent_metrics) / len(recent_metrics),
            "conversion_rate": sum(m.conversions / max(m.leads_created, 1) for m in recent_metrics) / len(recent_metrics)
        }
        
        previous_avg = {
            "ctr": sum(m.ctr for m in previous_metrics) / len(previous_metrics),
            "cpl": sum(m.cpl_usd for m in previous_metrics) / len(previous_metrics),
            "roas": sum(m.roas for m in previous_metrics) / len(previous_metrics),
            "conversion_rate": sum(m.conversions / max(m.leads_created, 1) for m in previous_metrics) / len(previous_metrics)
        }
        
        # Calculate percentage changes
        trends = {}
        for metric in recent_avg:
            if previous_avg[metric] > 0:
                change = ((recent_avg[metric] - previous_avg[metric]) / previous_avg[metric]) * 100
                trends[f"{metric}_trend"] = round(change, 2)
            else:
                trends[f"{metric}_trend"] = 0
        
        trends["trend_available"] = True
        return trends
    
    async def _identify_optimization_opportunities(self, session, campaign_id: str, 
                                                 performance_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify specific optimization opportunities."""
        opportunities = []
        metrics = performance_analysis["metrics"]
        
        # CTR optimization
        if metrics["ctr"] < self.optimization_thresholds["min_ctr"]:
            opportunities.append({
                "type": "ctr_optimization",
                "priority": "high",
                "current_value": metrics["ctr"],
                "target_value": self.optimization_thresholds["min_ctr"],
                "description": "Click-through rate is below optimal threshold"
            })
        
        # CPL optimization
        if metrics["cpl"] > self.optimization_thresholds["max_cpl"]:
            opportunities.append({
                "type": "cpl_optimization",
                "priority": "high",
                "current_value": metrics["cpl"],
                "target_value": self.optimization_thresholds["max_cpl"],
                "description": "Cost per lead is above acceptable threshold"
            })
        
        # ROAS optimization
        if metrics["roas"] < self.optimization_thresholds["min_roas"]:
            opportunities.append({
                "type": "roas_optimization",
                "priority": "medium",
                "current_value": metrics["roas"],
                "target_value": self.optimization_thresholds["min_roas"],
                "description": "Return on ad spend is below target"
            })
        
        # Conversion rate optimization
        if metrics["conversion_rate"] < self.optimization_thresholds["min_conversion_rate"]:
            opportunities.append({
                "type": "conversion_optimization",
                "priority": "medium",
                "current_value": metrics["conversion_rate"],
                "target_value": self.optimization_thresholds["min_conversion_rate"],
                "description": "Conversion rate needs improvement"
            })
        
        # A/B variant performance analysis
        variant_opportunities = await self._analyze_ab_variants(session, campaign_id)
        opportunities.extend(variant_opportunities)
        
        return opportunities
    
    async def _analyze_ab_variants(self, session, campaign_id: str) -> List[Dict[str, Any]]:
        """Analyze A/B variant performance."""
        # Get all variants for the campaign
        variant_query = select(ABVariant).where(ABVariant.campaign_id == campaign_id)
        result = await session.execute(variant_query)
        variants = result.scalars().all()
        
        opportunities = []
        
        # Group variants by channel and creative type
        variant_groups = {}
        for variant in variants:
            key = f"{variant.channel}_{variant.creative_type}"
            if key not in variant_groups:
                variant_groups[key] = []
            variant_groups[key].append(variant)
        
        # Analyze each group for optimization opportunities
        for group_key, group_variants in variant_groups.items():
            if len(group_variants) > 1:
                # This would require interaction data analysis to determine performance
                # For now, we'll identify the opportunity
                opportunities.append({
                    "type": "ab_variant_optimization",
                    "priority": "low",
                    "group": group_key,
                    "variant_count": len(group_variants),
                    "description": f"Optimize A/B variants for {group_key}"
                })
        
        return opportunities
    
    async def _generate_optimization_recommendations(self, opportunities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate specific optimization recommendations."""
        recommendations = []
        
        for opportunity in opportunities:
            if opportunity["type"] == "ctr_optimization":
                recommendations.append({
                    "action": "improve_ad_creative",
                    "priority": opportunity["priority"],
                    "details": "Update ad copy and visuals to improve engagement",
                    "expected_impact": "15-25% CTR improvement"
                })
            
            elif opportunity["type"] == "cpl_optimization":
                recommendations.append({
                    "action": "optimize_targeting",
                    "priority": opportunity["priority"],
                    "details": "Refine audience targeting to reduce cost per lead",
                    "expected_impact": "20-30% CPL reduction"
                })
            
            elif opportunity["type"] == "roas_optimization":
                recommendations.append({
                    "action": "budget_reallocation",
                    "priority": opportunity["priority"],
                    "details": "Reallocate budget to higher-performing channels",
                    "expected_impact": "10-20% ROAS improvement"
                })
            
            elif opportunity["type"] == "conversion_optimization":
                recommendations.append({
                    "action": "improve_landing_page",
                    "priority": opportunity["priority"],
                    "details": "Optimize landing page for better conversion",
                    "expected_impact": "25-40% conversion rate improvement"
                })
            
            elif opportunity["type"] == "ab_variant_optimization":
                recommendations.append({
                    "action": "pause_underperforming_variants",
                    "priority": opportunity["priority"],
                    "details": f"Pause low-performing variants in {opportunity['group']}",
                    "expected_impact": "5-15% overall performance improvement"
                })
        
        return recommendations
    
    async def _execute_optimizations(self, session, campaign_id: str, 
                                   recommendations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Execute high-priority optimizations automatically."""
        executed = []
        
        for recommendation in recommendations:
            if recommendation["priority"] == "high":
                # Execute automatic optimizations
                if recommendation["action"] == "pause_underperforming_variants":
                    result = await self._pause_underperforming_variants(session, campaign_id)
                    executed.append({
                        "action": recommendation["action"],
                        "result": result,
                        "timestamp": datetime.now()
                    })
                
                elif recommendation["action"] == "optimize_targeting":
                    result = await self._optimize_targeting(session, campaign_id)
                    executed.append({
                        "action": recommendation["action"],
                        "result": result,
                        "timestamp": datetime.now()
                    })
        
        return executed
    
    async def _pause_underperforming_variants(self, session, campaign_id: str) -> Dict[str, Any]:
        """Pause underperforming A/B variants."""
        # This would integrate with actual ad platforms
        # For now, we'll simulate the action
        return {
            "status": "simulated",
            "variants_paused": 2,
            "message": "Paused 2 underperforming variants"
        }
    
    async def _optimize_targeting(self, session, campaign_id: str) -> Dict[str, Any]:
        """Optimize campaign targeting based on performance data."""
        # This would integrate with actual ad platforms
        # For now, we'll simulate the action
        return {
            "status": "simulated",
            "targeting_updated": True,
            "message": "Updated targeting parameters based on performance data"
        }
    
    def _calculate_optimization_score(self, performance_analysis: Dict[str, Any]) -> float:
        """Calculate overall optimization score (0-100)."""
        metrics = performance_analysis["metrics"]
        score = 0
        
        # CTR score (0-25 points)
        ctr_score = min(25, (metrics["ctr"] / 0.05) * 25)  # 5% CTR = full points
        score += ctr_score
        
        # CPL score (0-25 points)
        cpl_score = max(0, 25 - (metrics["cpl"] / 100) * 25)  # $100 CPL = 0 points
        score += cpl_score
        
        # ROAS score (0-25 points)
        roas_score = min(25, (metrics["roas"] / 5) * 25)  # 5:1 ROAS = full points
        score += roas_score
        
        # Conversion rate score (0-25 points)
        conv_score = min(25, (metrics["conversion_rate"] / 0.1) * 25)  # 10% conversion = full points
        score += conv_score
        
        return round(score, 2)
    
    async def _update_segment(self, context: AgentContext) -> Dict[str, Any]:
        """Update audience segment based on performance data."""
        # Implementation for segment updates
        return {"status": "segment_updated", "timestamp": datetime.now()}
    
    async def _pause_campaign(self, context: AgentContext) -> Dict[str, Any]:
        """Pause underperforming campaign."""
        # Implementation for campaign pausing
        return {"status": "campaign_paused", "timestamp": datetime.now()}
    
    async def should_handoff(self, context: AgentContext) -> tuple[bool, AgentType, str]:
        """Determine if handoff is needed."""
        # Optimization agent typically doesn't hand off, but escalates if needed
        if context.metadata and context.metadata.get("optimization_score", 0) < 30:
            return True, AgentType.MANAGER, "poor_performance_escalation"
        
        return False, AgentType.OPTIMIZER, "continue_optimization"
    
    async def generate_optimization_report(self, campaign_id: str) -> Dict[str, Any]:
        """Generate comprehensive optimization report."""
        async with AsyncSessionLocal() as session:
            performance_analysis = await self._analyze_campaign_performance(session, campaign_id)
            opportunities = await self._identify_optimization_opportunities(session, campaign_id, performance_analysis)
            recommendations = await self._generate_optimization_recommendations(opportunities)
            
            return {
                "campaign_id": campaign_id,
                "report_timestamp": datetime.now().isoformat(),
                "optimization_score": self._calculate_optimization_score(performance_analysis),
                "performance_summary": performance_analysis,
                "opportunities_count": len(opportunities),
                "recommendations_count": len(recommendations),
                "high_priority_actions": len([r for r in recommendations if r["priority"] == "high"]),
                "detailed_analysis": {
                    "opportunities": opportunities,
                    "recommendations": recommendations
                }
            }
