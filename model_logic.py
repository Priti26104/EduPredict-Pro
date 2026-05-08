"""
Model Logic Module
Implements filtering, probability calculation, ranking, and scoring algorithms
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Tuple
from dataclasses import dataclass
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class CollegePrediction:
    """Data class for college prediction result"""
    college_name: str
    branch: str
    cutoff_percentile: float
    student_percentile: float
    probability: float
    classification: str
    competitiveness_score: float
    branch_demand_index: float
    recommendation_score: float


class PredictionModel:
    """
    Core prediction logic for college admission probability
    Implements filtering, probability calculation, and ranking
    """
    
    def __init__(self, mh_data: pd.DataFrame, all_india_data: pd.DataFrame):
        """
        Initialize prediction model with datasets
        
        Args:
            mh_data: Maharashtra state cutoff data
            all_india_data: All India cutoff data
        """
        self.mh_data = mh_data.copy()
        self.all_india_data = all_india_data.copy()
        self.branch_demand_index = self._calculate_branch_demand_index()
        
    def _calculate_branch_demand_index(self) -> Dict[str, float]:
        """
        Calculate branch demand index based on frequency in dataset
        More seats/colleges offering = higher demand
        
        Returns:
            Dictionary mapping branch to demand index (0-100)
        """
        # Combine both datasets
        all_data = pd.concat([self.mh_data, self.all_india_data], ignore_index=True)
        
        # Count branches
        branch_counts = all_data['Branch'].value_counts()
        total_entries = len(all_data)
        
        # Normalize to 0-100 scale
        demand_index = {}
        max_count = branch_counts.max()
        
        for branch in all_data['Branch'].unique():
            count = branch_counts.get(branch, 0)
            # Demand index: (count / max_count) * 100
            demand_index[branch] = min(100, (count / max_count * 100) if max_count > 0 else 0)
        
        logger.info(f"Calculated demand index for {len(demand_index)} branches")
        return demand_index
    
    def _calculate_percentile_gap(self, student_percentile: float, 
                                   cutoff_percentile: float) -> float:
        """
        Calculate percentile gap
        Positive = student is ahead, Negative = student is behind
        
        Args:
            student_percentile: Student's percentile
            cutoff_percentile: Cutoff percentile
        Returns:
            Percentile gap
        """
        return student_percentile - cutoff_percentile
    
    def _calculate_probability(self, percentile_gap: float) -> float:
        """
        Calculate admission probability using logistic function
        probability = 1 / (1 + e^(-percentile_gap))
        
        Logistic function properties:
        - At gap=0: probability ≈ 50%
        - At gap=5: probability ≈ 99.3%
        - At gap=-5: probability ≈ 0.7%
        
        Args:
            percentile_gap: Difference between student and cutoff percentile
        Returns:
            Probability as percentage (0-100)
        """
        try:
            # Scale the gap for better probability distribution
            # Each percentile point becomes more significant
            scaled_gap = percentile_gap / 2.0
            
            # Logistic function
            probability = 1 / (1 + np.exp(-scaled_gap))
            
            # Convert to percentage
            return probability * 100
        except:
            return 0.0
    
    def _classify_college(self, percentile_gap: float) -> str:
        """
        Classify college as Safe/Moderate/Dream based on percentile gap
        
        Rules:
        - percentile_gap >= 2 → SAFE (student well ahead)
        - -2 < percentile_gap < 2 → MODERATE (borderline)
        - percentile_gap <= -2 → DREAM (student behind, low chance)
        
        Args:
            percentile_gap: Difference between student and cutoff percentile
        Returns:
            Classification: 'SAFE', 'MODERATE', or 'DREAM'
        """
        if percentile_gap >= 2:
            return 'SAFE'
        elif percentile_gap <= -2:
            return 'DREAM'
        else:
            return 'MODERATE'
    
    def _calculate_competitiveness_score(self, cutoff_percentile: float,
                                         max_cutoff: float) -> float:
        """
        Calculate competitiveness score based on cutoff percentile
        Higher cutoff = more competitive = higher score
        
        Args:
            cutoff_percentile: College's cutoff percentile
            max_cutoff: Maximum cutoff in dataset
        Returns:
            Competitiveness score (0-100)
        """
        if max_cutoff <= 0:
            return 0
        
        # Normalize: (cutoff / max_cutoff) * 100
        competitiveness = (cutoff_percentile / max_cutoff) * 100
        return min(100, competitiveness)
    
    def _calculate_recommendation_score(self, probability: float,
                                       competitiveness_score: float,
                                       branch_demand: float) -> float:
        """
        Calculate overall recommendation score
        Combines: Admission Probability (60%) + Competitiveness (25%) + Demand (15%)
        
        Args:
            probability: Admission probability (0-100)
            competitiveness_score: College competitiveness (0-100)
            branch_demand: Branch demand index (0-100)
        Returns:
            Recommendation score (0-100)
        """
        score = (
            probability * 0.60 +
            competitiveness_score * 0.25 +
            branch_demand * 0.15
        )
        return min(100, max(0, score))
    
    def filter_and_predict(self, student_percentile: float, branch: str,
                          category: str = None, seat_type: str = "MH State") -> List[CollegePrediction]:
        """
        Main prediction function
        Filters colleges and calculates probabilities
        
        Args:
            student_percentile: Student's percentile (0-100)
            branch: Preferred branch name
            category: Optional category filter
            seat_type: "MH State" or "All India"
        Returns:
            List of CollegePrediction objects sorted by recommendation score
        """
        
        # Select appropriate dataset
        if seat_type.lower() == "all india":
            data = self.all_india_data.copy()
            logger.info("Using All India dataset")
        else:
            data = self.mh_data.copy()
            logger.info("Using Maharashtra state dataset")
        
        # Filter by branch (case-insensitive)
        filtered = data[
            data['Branch'].str.lower().str.contains(branch.lower(), na=False)
        ].copy()
        
        if len(filtered) == 0:
            logger.warning(f"No colleges found for branch: {branch}")
            return []
        
        # Filter by category if provided
        if category and category.lower() != 'all':
            filtered = filtered[
                filtered['Category'].str.upper().str.contains(category.upper(), na=False)
            ].copy()
        
        if len(filtered) == 0:
            logger.warning(f"No colleges found for category: {category}")
            return []
        
        # Calculate metrics for each college
        predictions = []
        max_cutoff = filtered['Percentile'].max()
        
        for _, row in filtered.iterrows():
            cutoff_percentile = row['Percentile']
            percentile_gap = self._calculate_percentile_gap(
                student_percentile, cutoff_percentile
            )
            
            probability = self._calculate_probability(percentile_gap)
            classification = self._classify_college(percentile_gap)
            competitiveness = self._calculate_competitiveness_score(
                cutoff_percentile, max_cutoff
            )
            
            branch_demand = self.branch_demand_index.get(row['Branch'], 50)
            
            recommendation_score = self._calculate_recommendation_score(
                probability, competitiveness, branch_demand
            )
            
            prediction = CollegePrediction(
                college_name=row['College Name'],
                branch=row['Branch'],
                cutoff_percentile=round(cutoff_percentile, 2),
                student_percentile=student_percentile,
                probability=round(probability, 2),
                classification=classification,
                competitiveness_score=round(competitiveness, 2),
                branch_demand_index=round(branch_demand, 2),
                recommendation_score=round(recommendation_score, 2)
            )
            
            predictions.append(prediction)
        
        # Sort by recommendation score (highest first), then by probability
        predictions.sort(
            key=lambda x: (x.recommendation_score, x.probability),
            reverse=True
        )
        
        logger.info(f"Generated {len(predictions)} predictions")
        return predictions
    
    def get_classification_counts(self, predictions: List[CollegePrediction]) -> Dict[str, int]:
        """
        Get count of colleges by classification
        
        Args:
            predictions: List of predictions
        Returns:
            Dictionary with counts for each classification
        """
        counts = {'SAFE': 0, 'MODERATE': 0, 'DREAM': 0}
        
        for pred in predictions:
            counts[pred.classification] += 1
        
        return counts
    
    def get_probability_distribution(self, predictions: List[CollegePrediction]) -> Dict[str, list]:
        """
        Get probability distribution for charting
        
        Args:
            predictions: List of predictions
        Returns:
            Dictionary with college names and probabilities for top results
        """
        # Return top 15 colleges
        top_preds = predictions[:15]
        
        return {
            'colleges': [p.college_name[:30] for p in top_preds],  # Truncate long names
            'probabilities': [p.probability for p in top_preds],
            'classifications': [p.classification for p in top_preds]
        }


# Example usage and testing
if __name__ == "__main__":
    from data_loader import DataLoader
    
    # Load data
    loader = DataLoader(data_dir="../data")
    mh_data, ai_data = loader.load_all()
    
    # Initialize model
    model = PredictionModel(mh_data, ai_data)
    
    # Test prediction
    student_percentile = 95.5
    branch = "Computer Science and Engineering"
    category = "Open"
    seat_type = "MH State"
    
    print(f"\n=== Testing Prediction ===")
    print(f"Student Percentile: {student_percentile}")
    print(f"Branch: {branch}")
    print(f"Category: {category}")
    print(f"Seat Type: {seat_type}")
    
    predictions = model.filter_and_predict(
        student_percentile, branch, category, seat_type
    )
    
    print(f"\n=== Top 5 Predictions ===")
    for i, pred in enumerate(predictions[:5], 1):
        print(f"\n{i}. {pred.college_name}")
        print(f"   Branch: {pred.branch}")
        print(f"   Cutoff: {pred.cutoff_percentile}%")
        print(f"   Your Percentile: {pred.student_percentile}%")
        print(f"   Probability: {pred.probability}%")
        print(f"   Classification: {pred.classification}")
        print(f"   Recommendation Score: {pred.recommendation_score}")
    
    # Classification summary
    counts = model.get_classification_counts(predictions)
    print(f"\n=== Classification Summary ===")
    print(f"Safe Colleges: {counts['SAFE']}")
    print(f"Moderate Colleges: {counts['MODERATE']}")
    print(f"Dream Colleges: {counts['DREAM']}")