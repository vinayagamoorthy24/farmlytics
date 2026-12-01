# Recommendation Discrepancy Report

This report documents cases where the engine's Top-5 recommendations disagreed with official guidance, and identifies which rule caused the discrepancy.

## Thanjavur
- **Thanjavur** | kharif | rainfed: Missing `black_gram` from Top-5. **Root cause**: black_gram: Infeasible: Effective water supply (237mm) is below minimum biological requirement (250mm).; High market price volatility.
- **Thanjavur** | kharif | rainfed: Missing `black_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (237mm) is below minimum biological requirement (250mm).; High market price volatility.
- **Thanjavur** | kharif | rainfed: Missing `green_gram` from Top-5. **Root cause**: black_gram: Infeasible: Effective water supply (237mm) is below minimum biological requirement (250mm).; High market price volatility.
- **Thanjavur** | kharif | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (237mm) is below minimum biological requirement (250mm).; High market price volatility.
- **Thanjavur** | kharif | canal: Missing `rice_paddy` from Top-5. **Root cause**: rice_paddy: Infeasible: Effective water supply (990mm) is below minimum biological requirement (1200mm).
- **Thanjavur** | kharif | canal: Missing `rice_paddy` from Top-5. **Root cause**: green_gram: High market price volatility.
- **Thanjavur** | kharif | canal: Missing `green_gram` from Top-5. **Root cause**: rice_paddy: Infeasible: Effective water supply (990mm) is below minimum biological requirement (1200mm).
- **Thanjavur** | kharif | canal: Missing `green_gram` from Top-5. **Root cause**: green_gram: High market price volatility.
- **Thanjavur** | kharif | borewell: Missing `black_gram` from Top-5. **Root cause**: black_gram: High market price volatility.
- **Thanjavur** | kharif | borewell: Missing `black_gram` from Top-5. **Root cause**: green_gram: High market price volatility.
- **Thanjavur** | kharif | borewell: Missing `green_gram` from Top-5. **Root cause**: black_gram: High market price volatility.
- **Thanjavur** | kharif | borewell: Missing `green_gram` from Top-5. **Root cause**: green_gram: High market price volatility.
- **Thanjavur** | rabi | rainfed: Missing `groundnut` from Top-5. **Root cause**: groundnut: Infeasible: Effective water supply (434mm) is below minimum biological requirement (500mm).
- **Thanjavur** | rabi | borewell: Missing `black_gram` from Top-5. **Root cause**: black_gram: High market price volatility.
- **Thanjavur** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (119mm) is below minimum biological requirement (250mm).; High market price volatility.
- **Thanjavur** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: black_gram: Infeasible: Effective water supply (119mm) is below minimum biological requirement (250mm).; Infeasible: Biological season mismatch (Black Gram (Urad Dal) is agronomically adapted to Kharif, Rabi, not Summer).
- **Thanjavur** | summer | rainfed: Missing `black_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (119mm) is below minimum biological requirement (250mm).; High market price volatility.
- **Thanjavur** | summer | rainfed: Missing `black_gram` from Top-5. **Root cause**: black_gram: Infeasible: Effective water supply (119mm) is below minimum biological requirement (250mm).; Infeasible: Biological season mismatch (Black Gram (Urad Dal) is agronomically adapted to Kharif, Rabi, not Summer).
- **Thanjavur** | summer | canal: Missing `black_gram` from Top-5. **Root cause**: black_gram: Infeasible: Biological season mismatch (Black Gram (Urad Dal) is agronomically adapted to Kharif, Rabi, not Summer).; High market price volatility.
- **Thanjavur** | summer | borewell: Missing `black_gram` from Top-5. **Root cause**: black_gram: Infeasible: Biological season mismatch (Black Gram (Urad Dal) is agronomically adapted to Kharif, Rabi, not Summer).; High market price volatility.

## Tiruchirappalli
- **Tiruchirappalli** | rabi | canal: Missing `rice_paddy` from Top-5. **Root cause**: rice_paddy: Infeasible: Effective water supply (981mm) is below minimum biological requirement (1200mm).
- **Tiruchirappalli** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (68mm) is below minimum biological requirement (250mm).; High market price volatility.
- **Tiruchirappalli** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: black_gram: Infeasible: Effective water supply (68mm) is below minimum biological requirement (250mm).; Infeasible: Biological season mismatch (Black Gram (Urad Dal) is agronomically adapted to Kharif, Rabi, not Summer).
- **Tiruchirappalli** | summer | rainfed: Missing `black_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (68mm) is below minimum biological requirement (250mm).; High market price volatility.
- **Tiruchirappalli** | summer | rainfed: Missing `black_gram` from Top-5. **Root cause**: black_gram: Infeasible: Effective water supply (68mm) is below minimum biological requirement (250mm).; Infeasible: Biological season mismatch (Black Gram (Urad Dal) is agronomically adapted to Kharif, Rabi, not Summer).
- **Tiruchirappalli** | summer | canal: Missing `black_gram` from Top-5. **Root cause**: black_gram: Infeasible: Biological season mismatch (Black Gram (Urad Dal) is agronomically adapted to Kharif, Rabi, not Summer).; High market price volatility.
- **Tiruchirappalli** | summer | borewell: Missing `black_gram` from Top-5. **Root cause**: black_gram: Infeasible: Biological season mismatch (Black Gram (Urad Dal) is agronomically adapted to Kharif, Rabi, not Summer).; High market price volatility.

## Coimbatore
- **Coimbatore** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (65mm) is below minimum biological requirement (250mm).; High market price volatility.
- **Coimbatore** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: black_gram: Infeasible: Effective water supply (65mm) is below minimum biological requirement (250mm).; Infeasible: Biological season mismatch (Black Gram (Urad Dal) is agronomically adapted to Kharif, Rabi, not Summer).
- **Coimbatore** | summer | rainfed: Missing `black_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (65mm) is below minimum biological requirement (250mm).; High market price volatility.
- **Coimbatore** | summer | rainfed: Missing `black_gram` from Top-5. **Root cause**: black_gram: Infeasible: Effective water supply (65mm) is below minimum biological requirement (250mm).; Infeasible: Biological season mismatch (Black Gram (Urad Dal) is agronomically adapted to Kharif, Rabi, not Summer).
- **Coimbatore** | summer | canal: Missing `black_gram` from Top-5. **Root cause**: black_gram: Infeasible: Biological season mismatch (Black Gram (Urad Dal) is agronomically adapted to Kharif, Rabi, not Summer).; High market price volatility.
- **Coimbatore** | summer | borewell: Missing `black_gram` from Top-5. **Root cause**: black_gram: Infeasible: Biological season mismatch (Black Gram (Urad Dal) is agronomically adapted to Kharif, Rabi, not Summer).; High market price volatility.

## Madurai
- **Madurai** | rabi | rainfed: Missing `sunflower` from Top-5. **Root cause**: sunflower: Infeasible: Effective water supply (279mm) is below minimum biological requirement (600mm).
- **Madurai** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (84mm) is below minimum biological requirement (250mm).; High market price volatility.
- **Madurai** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: black_gram: Infeasible: Effective water supply (84mm) is below minimum biological requirement (250mm).; Infeasible: Biological season mismatch (Black Gram (Urad Dal) is agronomically adapted to Kharif, Rabi, not Summer).
- **Madurai** | summer | rainfed: Missing `black_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (84mm) is below minimum biological requirement (250mm).; High market price volatility.
- **Madurai** | summer | rainfed: Missing `black_gram` from Top-5. **Root cause**: black_gram: Infeasible: Effective water supply (84mm) is below minimum biological requirement (250mm).; Infeasible: Biological season mismatch (Black Gram (Urad Dal) is agronomically adapted to Kharif, Rabi, not Summer).
- **Madurai** | summer | canal: Missing `black_gram` from Top-5. **Root cause**: black_gram: Infeasible: Biological season mismatch (Black Gram (Urad Dal) is agronomically adapted to Kharif, Rabi, not Summer).; High market price volatility.
- **Madurai** | summer | borewell: Missing `black_gram` from Top-5. **Root cause**: black_gram: Infeasible: Biological season mismatch (Black Gram (Urad Dal) is agronomically adapted to Kharif, Rabi, not Summer).; High market price volatility.

## Salem
- **Salem** | kharif | rainfed: Missing `cotton` from Top-5. **Root cause**: cotton: Infeasible: Effective water supply (272mm) is below minimum biological requirement (700mm).
- **Salem** | rabi | rainfed: Missing `sunflower` from Top-5. **Root cause**: sunflower: Infeasible: Effective water supply (242mm) is below minimum biological requirement (600mm).
- **Salem** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (91mm) is below minimum biological requirement (250mm).; High market price volatility.

## Dharmapuri
- **Dharmapuri** | rabi | rainfed: Missing `sunflower` from Top-5. **Root cause**: sunflower: Infeasible: Effective water supply (245mm) is below minimum biological requirement (600mm).
- **Dharmapuri** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (92mm) is below minimum biological requirement (250mm).; High market price volatility.
- **Dharmapuri** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: black_gram: Infeasible: Effective water supply (92mm) is below minimum biological requirement (250mm).; Infeasible: Biological season mismatch (Black Gram (Urad Dal) is agronomically adapted to Kharif, Rabi, not Summer).
- **Dharmapuri** | summer | rainfed: Missing `black_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (92mm) is below minimum biological requirement (250mm).; High market price volatility.
- **Dharmapuri** | summer | rainfed: Missing `black_gram` from Top-5. **Root cause**: black_gram: Infeasible: Effective water supply (92mm) is below minimum biological requirement (250mm).; Infeasible: Biological season mismatch (Black Gram (Urad Dal) is agronomically adapted to Kharif, Rabi, not Summer).
- **Dharmapuri** | summer | canal: Missing `black_gram` from Top-5. **Root cause**: black_gram: Infeasible: Biological season mismatch (Black Gram (Urad Dal) is agronomically adapted to Kharif, Rabi, not Summer).; High market price volatility.
- **Dharmapuri** | summer | borewell: Missing `black_gram` from Top-5. **Root cause**: black_gram: Infeasible: Biological season mismatch (Black Gram (Urad Dal) is agronomically adapted to Kharif, Rabi, not Summer).; High market price volatility.

## Krishnagiri
- **Krishnagiri** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (80mm) is below minimum biological requirement (250mm).; High market price volatility.

## Erode
- **Erode** | rabi | rainfed: Missing `sugarcane` from Top-5. **Root cause**: sugarcane: Infeasible: Effective water supply (187mm) is below minimum biological requirement (1500mm).
- **Erode** | rabi | canal: Missing `sugarcane` from Top-5. **Root cause**: sugarcane: Infeasible: Effective water supply (950mm) is below minimum biological requirement (1500mm).
- **Erode** | rabi | borewell: Missing `sugarcane` from Top-5. **Root cause**: sugarcane lower suitability (85%)
- **Erode** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (70mm) is below minimum biological requirement (250mm).; High market price volatility.

## Tiruppur
- **Tiruppur** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (60mm) is below minimum biological requirement (250mm).; High market price volatility.

## Cuddalore
- **Cuddalore** | kharif | rainfed: Missing `black_gram` from Top-5. **Root cause**: black_gram: Infeasible: Effective water supply (231mm) is below minimum biological requirement (250mm).; High market price volatility.
- **Cuddalore** | kharif | canal: Missing `rice_paddy` from Top-5. **Root cause**: rice_paddy: Infeasible: Effective water supply (985mm) is below minimum biological requirement (1200mm).
- **Cuddalore** | kharif | borewell: Missing `black_gram` from Top-5. **Root cause**: black_gram: High market price volatility.
- **Cuddalore** | rabi | rainfed: Missing `sugarcane` from Top-5. **Root cause**: sugarcane: Infeasible: Effective water supply (423mm) is below minimum biological requirement (1500mm).
- **Cuddalore** | rabi | rainfed: Missing `sugarcane` from Top-5. **Root cause**: groundnut: Infeasible: Effective water supply (423mm) is below minimum biological requirement (500mm).
- **Cuddalore** | rabi | rainfed: Missing `groundnut` from Top-5. **Root cause**: sugarcane: Infeasible: Effective water supply (423mm) is below minimum biological requirement (1500mm).
- **Cuddalore** | rabi | rainfed: Missing `groundnut` from Top-5. **Root cause**: groundnut: Infeasible: Effective water supply (423mm) is below minimum biological requirement (500mm).
- **Cuddalore** | rabi | canal: Missing `rice_paddy` from Top-5. **Root cause**: rice_paddy: Infeasible: Effective water supply (1138mm) is below minimum biological requirement (1200mm).
- **Cuddalore** | rabi | canal: Missing `rice_paddy` from Top-5. **Root cause**: sugarcane: Infeasible: Effective water supply (1138mm) is below minimum biological requirement (1500mm).
- **Cuddalore** | rabi | canal: Missing `sugarcane` from Top-5. **Root cause**: rice_paddy: Infeasible: Effective water supply (1138mm) is below minimum biological requirement (1200mm).
- **Cuddalore** | rabi | canal: Missing `sugarcane` from Top-5. **Root cause**: sugarcane: Infeasible: Effective water supply (1138mm) is below minimum biological requirement (1500mm).
- **Cuddalore** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (115mm) is below minimum biological requirement (250mm).; High market price volatility.

## Nagapattinam
- **Nagapattinam** | kharif | canal: Missing `rice_paddy` from Top-5. **Root cause**: rice_paddy: Infeasible: Effective water supply (1001mm) is below minimum biological requirement (1200mm).
- **Nagapattinam** | kharif | borewell: Missing `black_gram` from Top-5. **Root cause**: black_gram: High market price volatility.
- **Nagapattinam** | rabi | rainfed: Missing `rice_paddy` from Top-5. **Root cause**: rice_paddy: Infeasible: Effective water supply (604mm) is below minimum biological requirement (1200mm).; Soil Constraint: Poor drainage with moderate rain.
- **Nagapattinam** | rabi | rainfed: Missing `rice_paddy` from Top-5. **Root cause**: green_gram: Infeasible: Biological season mismatch (Green Gram (Moong Dal) is agronomically adapted to Kharif, Summer, not Rabi).; Soil Constraint: Poor drainage with moderate rain.
- **Nagapattinam** | rabi | rainfed: Missing `green_gram` from Top-5. **Root cause**: rice_paddy: Infeasible: Effective water supply (604mm) is below minimum biological requirement (1200mm).; Soil Constraint: Poor drainage with moderate rain.
- **Nagapattinam** | rabi | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Biological season mismatch (Green Gram (Moong Dal) is agronomically adapted to Kharif, Summer, not Rabi).; Soil Constraint: Poor drainage with moderate rain.
- **Nagapattinam** | rabi | canal: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Biological season mismatch (Green Gram (Moong Dal) is agronomically adapted to Kharif, Summer, not Rabi).; Soil Constraint: Poor drainage with moderate rain.
- **Nagapattinam** | rabi | borewell: Missing `black_gram` from Top-5. **Root cause**: black_gram: Soil Constraint: Poor drainage with moderate rain.; High market price volatility.
- **Nagapattinam** | rabi | borewell: Missing `black_gram` from Top-5. **Root cause**: green_gram: Infeasible: Biological season mismatch (Green Gram (Moong Dal) is agronomically adapted to Kharif, Summer, not Rabi).; Soil Constraint: Poor drainage with moderate rain.
- **Nagapattinam** | rabi | borewell: Missing `green_gram` from Top-5. **Root cause**: black_gram: Soil Constraint: Poor drainage with moderate rain.; High market price volatility.
- **Nagapattinam** | rabi | borewell: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Biological season mismatch (Green Gram (Moong Dal) is agronomically adapted to Kharif, Summer, not Rabi).; Soil Constraint: Poor drainage with moderate rain.
- **Nagapattinam** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (151mm) is below minimum biological requirement (250mm).; High market price volatility.

## Mayiladuthurai
- **Mayiladuthurai** | kharif | rainfed: Missing `black_gram` from Top-5. **Root cause**: black_gram: Infeasible: Effective water supply (211mm) is below minimum biological requirement (250mm).; High market price volatility.
- **Mayiladuthurai** | kharif | canal: Missing `rice_paddy` from Top-5. **Root cause**: rice_paddy: Infeasible: Effective water supply (969mm) is below minimum biological requirement (1200mm).
- **Mayiladuthurai** | kharif | borewell: Missing `black_gram` from Top-5. **Root cause**: black_gram: High market price volatility.
- **Mayiladuthurai** | rabi | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Biological season mismatch (Green Gram (Moong Dal) is agronomically adapted to Kharif, Summer, not Rabi).; High market price volatility.
- **Mayiladuthurai** | rabi | canal: Missing `rice_paddy` from Top-5. **Root cause**: rice_paddy: Infeasible: Effective water supply (1108mm) is below minimum biological requirement (1200mm).
- **Mayiladuthurai** | rabi | canal: Missing `rice_paddy` from Top-5. **Root cause**: green_gram: Infeasible: Biological season mismatch (Green Gram (Moong Dal) is agronomically adapted to Kharif, Summer, not Rabi).; High market price volatility.
- **Mayiladuthurai** | rabi | canal: Missing `green_gram` from Top-5. **Root cause**: rice_paddy: Infeasible: Effective water supply (1108mm) is below minimum biological requirement (1200mm).
- **Mayiladuthurai** | rabi | canal: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Biological season mismatch (Green Gram (Moong Dal) is agronomically adapted to Kharif, Summer, not Rabi).; High market price volatility.
- **Mayiladuthurai** | rabi | borewell: Missing `black_gram` from Top-5. **Root cause**: black_gram: High market price volatility.
- **Mayiladuthurai** | rabi | borewell: Missing `black_gram` from Top-5. **Root cause**: green_gram: Infeasible: Biological season mismatch (Green Gram (Moong Dal) is agronomically adapted to Kharif, Summer, not Rabi).; High market price volatility.
- **Mayiladuthurai** | rabi | borewell: Missing `green_gram` from Top-5. **Root cause**: black_gram: High market price volatility.
- **Mayiladuthurai** | rabi | borewell: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Biological season mismatch (Green Gram (Moong Dal) is agronomically adapted to Kharif, Summer, not Rabi).; High market price volatility.
- **Mayiladuthurai** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (105mm) is below minimum biological requirement (250mm).; High market price volatility.

## Ariyalur
- **Ariyalur** | kharif | rainfed: Missing `black_gram` from Top-5. **Root cause**: black_gram: Infeasible: Effective water supply (236mm) is below minimum biological requirement (250mm).; High market price volatility.
- **Ariyalur** | kharif | canal: Missing `rice_paddy` from Top-5. **Root cause**: rice_paddy: Infeasible: Effective water supply (989mm) is below minimum biological requirement (1200mm).
- **Ariyalur** | kharif | borewell: Missing `black_gram` from Top-5. **Root cause**: black_gram: High market price volatility.
- **Ariyalur** | rabi | rainfed: Missing `sugarcane` from Top-5. **Root cause**: sugarcane: Infeasible: Effective water supply (338mm) is below minimum biological requirement (1500mm).
- **Ariyalur** | rabi | rainfed: Missing `sugarcane` from Top-5. **Root cause**: groundnut: Infeasible: Effective water supply (338mm) is below minimum biological requirement (500mm).
- **Ariyalur** | rabi | rainfed: Missing `groundnut` from Top-5. **Root cause**: sugarcane: Infeasible: Effective water supply (338mm) is below minimum biological requirement (1500mm).
- **Ariyalur** | rabi | rainfed: Missing `groundnut` from Top-5. **Root cause**: groundnut: Infeasible: Effective water supply (338mm) is below minimum biological requirement (500mm).
- **Ariyalur** | rabi | canal: Missing `rice_paddy` from Top-5. **Root cause**: rice_paddy: Infeasible: Effective water supply (1070mm) is below minimum biological requirement (1200mm).
- **Ariyalur** | rabi | canal: Missing `rice_paddy` from Top-5. **Root cause**: sugarcane: Infeasible: Effective water supply (1070mm) is below minimum biological requirement (1500mm).
- **Ariyalur** | rabi | canal: Missing `sugarcane` from Top-5. **Root cause**: rice_paddy: Infeasible: Effective water supply (1070mm) is below minimum biological requirement (1200mm).
- **Ariyalur** | rabi | canal: Missing `sugarcane` from Top-5. **Root cause**: sugarcane: Infeasible: Effective water supply (1070mm) is below minimum biological requirement (1500mm).
- **Ariyalur** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (101mm) is below minimum biological requirement (250mm).; High market price volatility.

## Perambalur
- **Perambalur** | rabi | rainfed: Missing `sunflower` from Top-5. **Root cause**: sunflower: Infeasible: Effective water supply (295mm) is below minimum biological requirement (600mm).
- **Perambalur** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (88mm) is below minimum biological requirement (250mm).; High market price volatility.

## Namakkal
- **Namakkal** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (77mm) is below minimum biological requirement (250mm).; High market price volatility.

## Thoothukudi
- **Thoothukudi** | rabi | canal: Missing `pearl_millet` from Top-5. **Root cause**: pearl_millet: Infeasible: Biological season mismatch (Pearl Millet (Bajra) is agronomically adapted to Kharif, Summer, not Rabi).
- **Thoothukudi** | rabi | borewell: Missing `pearl_millet` from Top-5. **Root cause**: pearl_millet: Infeasible: Biological season mismatch (Pearl Millet (Bajra) is agronomically adapted to Kharif, Summer, not Rabi).
- **Thoothukudi** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (49mm) is below minimum biological requirement (250mm).; High market price volatility.

## Ramanathapuram
- **Ramanathapuram** | kharif | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (123mm) is below minimum biological requirement (250mm).; High market price volatility.
- **Ramanathapuram** | kharif | canal: Missing `green_gram` from Top-5. **Root cause**: green_gram: High market price volatility.
- **Ramanathapuram** | kharif | borewell: Missing `green_gram` from Top-5. **Root cause**: green_gram: High market price volatility.
- **Ramanathapuram** | rabi | canal: Missing `pearl_millet` from Top-5. **Root cause**: pearl_millet: Infeasible: Biological season mismatch (Pearl Millet (Bajra) is agronomically adapted to Kharif, Summer, not Rabi).
- **Ramanathapuram** | rabi | borewell: Missing `pearl_millet` from Top-5. **Root cause**: pearl_millet: Infeasible: Biological season mismatch (Pearl Millet (Bajra) is agronomically adapted to Kharif, Summer, not Rabi).
- **Ramanathapuram** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (62mm) is below minimum biological requirement (250mm).; High market price volatility.

## Dindigul
- **Dindigul** | rabi | rainfed: Missing `sunflower` from Top-5. **Root cause**: sunflower: Infeasible: Effective water supply (276mm) is below minimum biological requirement (600mm).
- **Dindigul** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (92mm) is below minimum biological requirement (250mm).; High market price volatility.

## Tirunelveli
- **Tirunelveli** | rabi | rainfed: Missing `sunflower` from Top-5. **Root cause**: sunflower: Infeasible: Effective water supply (239mm) is below minimum biological requirement (600mm).
- **Tirunelveli** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (72mm) is below minimum biological requirement (250mm).; High market price volatility.

## Virudhunagar
- **Virudhunagar** | rabi | rainfed: Missing `sunflower` from Top-5. **Root cause**: sunflower: Infeasible: Effective water supply (263mm) is below minimum biological requirement (600mm).
- **Virudhunagar** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (79mm) is below minimum biological requirement (250mm).; High market price volatility.

## Sivagangai
- **Sivagangai** | rabi | rainfed: Missing `groundnut` from Top-5. **Root cause**: groundnut: Infeasible: Effective water supply (333mm) is below minimum biological requirement (500mm).
- **Sivagangai** | rabi | rainfed: Missing `groundnut` from Top-5. **Root cause**: sunflower: Infeasible: Effective water supply (333mm) is below minimum biological requirement (600mm).
- **Sivagangai** | rabi | rainfed: Missing `sunflower` from Top-5. **Root cause**: groundnut: Infeasible: Effective water supply (333mm) is below minimum biological requirement (500mm).
- **Sivagangai** | rabi | rainfed: Missing `sunflower` from Top-5. **Root cause**: sunflower: Infeasible: Effective water supply (333mm) is below minimum biological requirement (600mm).
- **Sivagangai** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (91mm) is below minimum biological requirement (250mm).; High market price volatility.

## Kanyakumari
- **Kanyakumari** | kharif | canal: Missing `rice_paddy` from Top-5. **Root cause**: rice_paddy: Infeasible: Effective water supply (1024mm) is below minimum biological requirement (1200mm).
- **Kanyakumari** | rabi | canal: Missing `rice_paddy` from Top-5. **Root cause**: rice_paddy: Infeasible: Effective water supply (957mm) is below minimum biological requirement (1200mm).
- **Kanyakumari** | summer | rainfed: Missing `green_gram` from Top-5. **Root cause**: green_gram: Infeasible: Effective water supply (84mm) is below minimum biological requirement (250mm).; High market price volatility.

## Nilgiris
- **Nilgiris** | summer | borewell: Missing `maize` from Top-5. **Root cause**: maize: Infeasible: Biological season mismatch (Maize (Corn) is agronomically adapted to Kharif, Rabi, not Summer).


## Systemic Root Causes

### 1. Season Filter Over-Exclusion
The current season filter uses a strict list match. Crops grown in transitional sowing windows (e.g., late Kharif Sorghum that bleeds into Rabi) are incorrectly penalised. Source: TNAU Package of Practices.

### 2. Water Rule Under-Credits Irrigated Districts
In districts with confirmed canal irrigation (Cauvery Delta), the engine sometimes still penalises high-water crops under 'rainfed' scenarios because the seasonal effective rainfall threshold is too conservative.

### 3. Soil Mapping Granularity
districts.json uses a single soil_texture per district. In reality, districts have micro-level soil variation (e.g., Thanjavur has both alluvial and black cotton soils). A single texture collapses this nuance, causing soil mismatch penalties for crops that grow well in certain sub-regions.
