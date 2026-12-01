# Sensitivity Analysis of Production Engine Parameters

Tested across 1000 scenarios x 25 crops = 25000 evaluations in Tamil Nadu districts.

## Configuration 1: Baseline (Production Constants)
- **Description**: Canal 800mm, Borewell 1400mm, ET penalty 15
- **Distribution**: Safe: 31.5%, Moderate: 0.2%, High: 2.7%, Infeasible: 65.6%
- **Avg Explanation Length**: 95.7 characters per reason
- **Selection Modes**: Weighted Average (31.7%), Infeasible (65.6%), Limiting Factor (2.7%), 
- **Limiting Factors**: Climate (28.4%), Season (41.4%), Water (21.9%), Agro-Climatic Zone (2.4%), Flood (5.6%), Soil (0.3%), 

## Configuration 2: Canal Capacity 500mm (Constrained Surface Water)
- **Description**: Canal capacity reduced from 800mm to 500mm (simulates low reservoir storage)
- **Distribution**: Safe: 30.7%, Moderate: 0.2%, High: 2.6%, Infeasible: 66.5%
- **Avg Explanation Length**: 95.6 characters per reason
- **Selection Modes**: Weighted Average (30.9%), Infeasible (66.5%), Limiting Factor (2.6%), 
- **Limiting Factors**: Climate (27.5%), Season (41.4%), Water (23.0%), Agro-Climatic Zone (2.4%), Flood (5.4%), Soil (0.3%), 

## Configuration 3: Canal Capacity 1100mm (Surplus Surface Water)
- **Description**: Canal capacity increased to 1100mm (simulates full canal release year)
- **Distribution**: Safe: 34.6%, Moderate: 0.3%, High: 2.8%, Infeasible: 62.3%
- **Avg Explanation Length**: 95.8 characters per reason
- **Selection Modes**: Weighted Average (34.9%), Infeasible (62.3%), Limiting Factor (2.8%), 
- **Limiting Factors**: Climate (30.3%), Season (41.4%), Water (19.5%), Agro-Climatic Zone (2.4%), Flood (6.0%), Soil (0.3%), 

## Configuration 4: Borewell Capacity 1000mm (Groundwater Depletion)
- **Description**: Borewell capacity lowered to 1000mm (simulates critical water table stress)
- **Distribution**: Safe: 29.3%, Moderate: 0.2%, High: 2.6%, Infeasible: 67.9%
- **Avg Explanation Length**: 95.6 characters per reason
- **Selection Modes**: Weighted Average (29.5%), Infeasible (67.9%), Limiting Factor (2.6%), 
- **Limiting Factors**: Climate (25.8%), Season (41.4%), Water (24.7%), Agro-Climatic Zone (2.4%), Flood (5.4%), Soil (0.3%), 

## Configuration 5: Borewell Capacity 1800mm (Deep Aquifer High-Yield)
- **Description**: Borewell capacity raised to 1800mm (unconstrained groundwater supply)
- **Distribution**: Safe: 31.5%, Moderate: 0.2%, High: 2.7%, Infeasible: 65.6%
- **Avg Explanation Length**: 95.7 characters per reason
- **Selection Modes**: Weighted Average (31.7%), Infeasible (65.6%), Limiting Factor (2.7%), 
- **Limiting Factors**: Climate (28.4%), Season (41.4%), Water (21.8%), Agro-Climatic Zone (2.4%), Flood (5.6%), Soil (0.3%), 

## Configuration 6: ET Penalty 25 (Elevated Evaporative Demand)
- **Description**: Evapotranspiration penalty raised to 25 to test heightened heat-drought stress
- **Distribution**: Safe: 27.7%, Moderate: 0.2%, High: 6.5%, Infeasible: 65.6%
- **Avg Explanation Length**: 95.7 characters per reason
- **Selection Modes**: Limiting Factor (6.5%), Infeasible (65.6%), Weighted Average (27.9%), 
- **Limiting Factors**: Climate (28.5%), Season (41.4%), Water (21.9%), Agro-Climatic Zone (2.4%), Flood (5.5%), Soil (0.3%), 

