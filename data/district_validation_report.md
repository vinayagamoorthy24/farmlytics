# District-Level Validation Report

## Sources for Ground Truth
- TNAU Agritech Portal (agritech.tnau.ac.in)
- ICAR Agro-Climatic Zone Crop Calendars
- Tamil Nadu Department of Agriculture Crop Suitability

**Tested**: 24 districts x 3 seasons x 3 irrigation types = 207 combinations

---
## Thanjavur (Cauvery Delta Zone)
Soil: `clay` | Rainfall: 1053mm | Variability: medium

### Kharif
Expected crops (TNAU/ICAR): `rice_paddy, black_gram, green_gram, sesame`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | Yes | Yes | Yes | wheat, maize, sorghum | black_gram, green_gram |
| canal | No | No | No | maize, sorghum, pearl_millet | rice_paddy, green_gram |
| borewell | Yes | Yes | Yes | maize, sorghum, pearl_millet | black_gram, green_gram |

### Rabi
Expected crops (TNAU/ICAR): `rice_paddy, black_gram, groundnut`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | Yes | Yes | horsegram, mustard, sorghum | groundnut |
| canal | No | Yes | Yes | maize, sorghum, sunflower | None |
| borewell | Yes | Yes | Yes | maize, sorghum, sunflower | black_gram |

### Summer
Expected crops (TNAU/ICAR): `green_gram, black_gram, sesame`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram, black_gram |
| canal | No | Yes | Yes | pearl_millet, groundnut, sunflower | black_gram |
| borewell | No | Yes | Yes | pearl_millet, groundnut, sunflower | black_gram |

---
## Tiruchirappalli (Southern Zone)
Soil: `loam` | Rainfall: 696mm | Variability: medium

### Kharif
Expected crops (TNAU/ICAR): `sorghum, pearl_millet, groundnut, black_gram`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | Yes | rice_paddy, wheat, maize | None |
| canal | No | Yes | Yes | maize, finger_millet | None |
| borewell | No | Yes | Yes | rice_paddy, maize, finger_millet | None |

### Rabi
Expected crops (TNAU/ICAR): `rice_paddy, sorghum, groundnut`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | Yes | Yes | horsegram, wheat, maize | None |
| canal | No | Yes | Yes | maize, sunflower, horsegram | rice_paddy |
| borewell | Yes | Yes | Yes | maize, sunflower | None |

### Summer
Expected crops (TNAU/ICAR): `green_gram, sesame, black_gram`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram, black_gram |
| canal | No | Yes | Yes | pearl_millet, groundnut, sunflower | black_gram |
| borewell | No | Yes | Yes | pearl_millet, groundnut, sunflower | black_gram |

---
## Coimbatore (Western Zone)
Soil: `loam` | Rainfall: 666mm | Variability: medium

### Kharif
Expected crops (TNAU/ICAR): `maize, sorghum, cotton, groundnut`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | Yes | Yes | rice_paddy, wheat, pearl_millet | None |
| canal | Yes | Yes | Yes | pearl_millet, finger_millet | None |
| borewell | No | Yes | Yes | rice_paddy, pearl_millet, finger_millet | None |

### Rabi
Expected crops (TNAU/ICAR): `maize, sorghum, sunflower, groundnut`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | Yes | Yes | rice_paddy, wheat, pearl_millet | None |
| canal | Yes | Yes | Yes | horsegram | None |
| borewell | No | Yes | Yes | rice_paddy | None |

### Summer
Expected crops (TNAU/ICAR): `green_gram, sesame, black_gram`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram, black_gram |
| canal | No | Yes | Yes | pearl_millet, groundnut, sunflower | black_gram |
| borewell | No | Yes | Yes | pearl_millet, groundnut, sunflower | black_gram |

---
## Madurai (Southern Zone)
Soil: `loam` | Rainfall: 858mm | Variability: medium

### Kharif
Expected crops (TNAU/ICAR): `cotton, sorghum, groundnut, black_gram`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | Yes | rice_paddy, wheat, maize | None |
| canal | No | Yes | Yes | maize, pearl_millet, finger_millet | None |
| borewell | No | Yes | Yes | rice_paddy, maize, pearl_millet | None |

### Rabi
Expected crops (TNAU/ICAR): `sorghum, groundnut, sunflower`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | horsegram, mustard, black_gram | sunflower |
| canal | No | Yes | Yes | maize, horsegram | None |
| borewell | No | Yes | Yes | rice_paddy, maize | None |

### Summer
Expected crops (TNAU/ICAR): `green_gram, black_gram`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram, black_gram |
| canal | No | No | Yes | pearl_millet, groundnut, sesame | black_gram |
| borewell | No | No | No | pearl_millet, groundnut, sesame | black_gram |

---
## Salem (North Western Zone)
Soil: `loam` | Rainfall: 930mm | Variability: medium

### Kharif
Expected crops (TNAU/ICAR): `maize, sorghum, cotton, groundnut`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | Yes | green_gram, black_gram, rice_paddy | cotton |
| canal | Yes | Yes | Yes | pearl_millet, finger_millet | None |
| borewell | No | Yes | Yes | rice_paddy, pearl_millet, finger_millet | None |

### Rabi
Expected crops (TNAU/ICAR): `sorghum, sunflower, maize`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | horsegram, mustard, black_gram | sunflower |
| canal | No | Yes | Yes | groundnut, potato | None |
| borewell | No | Yes | Yes | rice_paddy, groundnut | None |

### Summer
Expected crops (TNAU/ICAR): `green_gram, sesame`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram |
| canal | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |
| borewell | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |

---
## Dharmapuri (North Western Zone)
Soil: `loam` | Rainfall: 942mm | Variability: medium

### Kharif
Expected crops (TNAU/ICAR): `groundnut, maize, sorghum, black_gram`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | Yes | Yes | green_gram, rice_paddy, wheat | None |
| canal | No | Yes | Yes | pearl_millet, finger_millet | None |
| borewell | No | Yes | Yes | rice_paddy, pearl_millet, finger_millet | None |

### Rabi
Expected crops (TNAU/ICAR): `sorghum, sunflower, groundnut`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | horsegram, mustard, black_gram | sunflower |
| canal | No | Yes | Yes | maize, potato | None |
| borewell | No | Yes | Yes | rice_paddy, maize | None |

### Summer
Expected crops (TNAU/ICAR): `green_gram, black_gram`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram, black_gram |
| canal | No | No | Yes | pearl_millet, groundnut, sesame | black_gram |
| borewell | No | No | No | pearl_millet, groundnut, sesame | black_gram |

---
## Krishnagiri (North Western Zone)
Soil: `loam` | Rainfall: 820mm | Variability: medium

### Kharif
Expected crops (TNAU/ICAR): `groundnut, maize, sorghum`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | Yes | green_gram, black_gram, rice_paddy | None |
| canal | No | Yes | Yes | pearl_millet, finger_millet | None |
| borewell | No | Yes | Yes | rice_paddy, pearl_millet, finger_millet | None |

### Rabi
Expected crops (TNAU/ICAR): `sorghum, groundnut, sunflower`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | Yes | rice_paddy, wheat, maize | None |
| canal | No | Yes | Yes | maize, potato | None |
| borewell | No | Yes | Yes | rice_paddy, maize | None |

### Summer
Expected crops (TNAU/ICAR): `green_gram, sesame`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram |
| canal | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |
| borewell | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |

---
## Erode (Western Zone)
Soil: `loam` | Rainfall: 720mm | Variability: medium

### Kharif
Expected crops (TNAU/ICAR): `cotton, sorghum, groundnut, maize`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | Yes | Yes | rice_paddy, wheat, pearl_millet | None |
| canal | No | Yes | Yes | pearl_millet, finger_millet | None |
| borewell | No | Yes | Yes | rice_paddy, pearl_millet, finger_millet | None |

### Rabi
Expected crops (TNAU/ICAR): `sugarcane, sorghum, sunflower`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | Yes | rice_paddy, wheat, maize | sugarcane |
| canal | No | Yes | Yes | maize, groundnut, horsegram | sugarcane |
| borewell | No | Yes | Yes | rice_paddy, maize, groundnut | sugarcane |

### Summer
Expected crops (TNAU/ICAR): `green_gram, sesame`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram |
| canal | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |
| borewell | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |

---
## Tiruppur (Western Zone)
Soil: `loam` | Rainfall: 618mm | Variability: medium

### Kharif
Expected crops (TNAU/ICAR): `cotton, maize, sorghum, groundnut`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | Yes | Yes | rice_paddy, wheat, pearl_millet | None |
| canal | No | Yes | Yes | pearl_millet, finger_millet | None |
| borewell | No | Yes | Yes | rice_paddy, pearl_millet, finger_millet | None |

### Rabi
Expected crops (TNAU/ICAR): `sorghum, maize, sunflower`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | Yes | Yes | rice_paddy, wheat, pearl_millet | None |
| canal | No | Yes | Yes | groundnut, horsegram | None |
| borewell | No | Yes | Yes | rice_paddy, groundnut | None |

### Summer
Expected crops (TNAU/ICAR): `green_gram, sesame`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram |
| canal | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |
| borewell | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |

---
## Cuddalore (North Eastern Zone)
Soil: `loam` | Rainfall: 1183mm | Variability: medium

### Kharif
Expected crops (TNAU/ICAR): `rice_paddy, groundnut, black_gram`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | Yes | Yes | Yes | wheat, maize, sorghum | black_gram |
| canal | No | No | Yes | maize, sorghum, pearl_millet | rice_paddy |
| borewell | Yes | Yes | Yes | maize, sorghum, pearl_millet | black_gram |

### Rabi
Expected crops (TNAU/ICAR): `rice_paddy, sugarcane, groundnut`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | horsegram, mustard, black_gram | sugarcane, groundnut |
| canal | No | Yes | Yes | maize, sorghum, sunflower | rice_paddy, sugarcane |
| borewell | Yes | Yes | Yes | maize, sorghum, sunflower | None |

### Summer
Expected crops (TNAU/ICAR): `green_gram, sesame`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram |
| canal | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |
| borewell | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |

---
## Nagapattinam (Cauvery Delta Zone)
Soil: `clay` | Rainfall: 1341mm | Variability: high

### Kharif
Expected crops (TNAU/ICAR): `rice_paddy, sesame, black_gram`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | Yes | Yes | green_gram, wheat, maize | None |
| canal | No | No | No | maize, sorghum, pearl_millet | rice_paddy |
| borewell | Yes | Yes | Yes | maize, sorghum, pearl_millet | black_gram |

### Rabi
Expected crops (TNAU/ICAR): `rice_paddy, black_gram, green_gram`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | maize, sorghum, groundnut | rice_paddy, green_gram |
| canal | Yes | Yes | Yes | maize, sorghum, groundnut | green_gram |
| borewell | Yes | Yes | Yes | maize, sorghum, groundnut | black_gram, green_gram |

### Summer
Expected crops (TNAU/ICAR): `sesame, green_gram`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram |
| canal | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |
| borewell | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |

---
## Mayiladuthurai (Cauvery Delta Zone)
Soil: `loam` | Rainfall: 1079mm | Variability: medium

### Kharif
Expected crops (TNAU/ICAR): `rice_paddy, black_gram, sesame`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | Yes | Yes | Yes | wheat, maize, sorghum | black_gram |
| canal | No | No | No | maize, sorghum, pearl_millet | rice_paddy |
| borewell | Yes | Yes | Yes | maize, sorghum, pearl_millet | black_gram |

### Rabi
Expected crops (TNAU/ICAR): `rice_paddy, black_gram, green_gram`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | Yes | Yes | horsegram, mustard, onion | green_gram |
| canal | No | No | No | maize, sorghum, groundnut | rice_paddy, green_gram |
| borewell | Yes | Yes | Yes | maize, sorghum, groundnut | black_gram, green_gram |

### Summer
Expected crops (TNAU/ICAR): `green_gram, sesame`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram |
| canal | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |
| borewell | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |

---
## Ariyalur (Cauvery Delta Zone)
Soil: `clay` | Rainfall: 900mm | Variability: medium

### Kharif
Expected crops (TNAU/ICAR): `rice_paddy, groundnut, black_gram`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | Yes | Yes | Yes | wheat, maize, sorghum | black_gram |
| canal | No | No | Yes | maize, sorghum, pearl_millet | rice_paddy |
| borewell | Yes | Yes | Yes | maize, sorghum, pearl_millet | black_gram |

### Rabi
Expected crops (TNAU/ICAR): `rice_paddy, sugarcane, groundnut`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | Yes | horsegram, mustard, black_gram | sugarcane, groundnut |
| canal | No | Yes | Yes | maize, sorghum, sunflower | rice_paddy, sugarcane |
| borewell | Yes | Yes | Yes | maize, sorghum, sunflower | None |

### Summer
Expected crops (TNAU/ICAR): `green_gram, sesame`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram |
| canal | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |
| borewell | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |

---
## Perambalur (Cauvery Delta Zone)
Soil: `loam` | Rainfall: 908mm | Variability: medium

### Kharif
Expected crops (TNAU/ICAR): `sorghum, groundnut, cotton, black_gram`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | Yes | rice_paddy, wheat, maize | None |
| canal | No | Yes | Yes | maize, pearl_millet, finger_millet | None |
| borewell | No | Yes | Yes | rice_paddy, maize, pearl_millet | None |

### Rabi
Expected crops (TNAU/ICAR): `sorghum, groundnut, sunflower`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | horsegram, mustard, black_gram | sunflower |
| canal | No | Yes | Yes | maize, horsegram | None |
| borewell | No | Yes | Yes | rice_paddy, maize | None |

### Summer
Expected crops (TNAU/ICAR): `green_gram, sesame`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram |
| canal | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |
| borewell | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |

---
## Namakkal (North Western Zone)
Soil: `loam` | Rainfall: 791mm | Variability: medium

### Kharif
Expected crops (TNAU/ICAR): `maize, sorghum, groundnut`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | Yes | Yes | rice_paddy, wheat, pearl_millet | None |
| canal | Yes | Yes | Yes | pearl_millet, finger_millet | None |
| borewell | No | Yes | Yes | rice_paddy, pearl_millet, finger_millet | None |

### Rabi
Expected crops (TNAU/ICAR): `maize, sorghum, sunflower`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | Yes | horsegram, rice_paddy, wheat | None |
| canal | Yes | Yes | Yes | groundnut, potato | None |
| borewell | No | Yes | Yes | rice_paddy, groundnut | None |

### Summer
Expected crops (TNAU/ICAR): `green_gram, sesame`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram |
| canal | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |
| borewell | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |

---
## Thoothukudi (Southern Zone)
Soil: `sand` | Rainfall: 655mm | Variability: high

### Kharif
Expected crops (TNAU/ICAR): `pearl_millet, groundnut, sesame, sorghum`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | Yes | rice_paddy, wheat, maize | None |
| canal | No | Yes | Yes | maize, finger_millet | None |
| borewell | No | Yes | Yes | rice_paddy, maize, finger_millet | None |

### Rabi
Expected crops (TNAU/ICAR): `pearl_millet, sorghum, groundnut`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | Yes | rice_paddy, wheat, maize | None |
| canal | No | Yes | Yes | maize, sunflower, horsegram | pearl_millet |
| borewell | No | Yes | Yes | rice_paddy, maize, sunflower | pearl_millet |

### Summer
Expected crops (TNAU/ICAR): `green_gram, sesame`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram |
| canal | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |
| borewell | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |

---
## Ramanathapuram (Southern Zone)
Soil: `sand` | Rainfall: 821mm | Variability: high

### Kharif
Expected crops (TNAU/ICAR): `pearl_millet, green_gram, groundnut, sesame`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | Yes | rice_paddy, wheat, maize | green_gram |
| canal | No | Yes | Yes | maize, sorghum, finger_millet | green_gram |
| borewell | No | No | Yes | rice_paddy, maize, sorghum | green_gram |

### Rabi
Expected crops (TNAU/ICAR): `pearl_millet, sorghum, groundnut`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | Yes | horsegram, rice_paddy, wheat | None |
| canal | No | Yes | Yes | maize, sunflower, horsegram | pearl_millet |
| borewell | No | Yes | Yes | rice_paddy, maize, sunflower | pearl_millet |

### Summer
Expected crops (TNAU/ICAR): `green_gram, sesame`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram |
| canal | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |
| borewell | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |

---
## Dindigul (Southern Zone)
Soil: `loam` | Rainfall: 945mm | Variability: medium

### Kharif
Expected crops (TNAU/ICAR): `maize, groundnut, sorghum, cotton`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | Yes | green_gram, black_gram, rice_paddy | None |
| canal | Yes | Yes | Yes | pearl_millet, finger_millet | None |
| borewell | No | Yes | Yes | rice_paddy, pearl_millet, finger_millet | None |

### Rabi
Expected crops (TNAU/ICAR): `sorghum, sunflower, groundnut`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | horsegram, mustard, black_gram | sunflower |
| canal | No | Yes | Yes | maize, horsegram | None |
| borewell | No | Yes | Yes | rice_paddy, maize | None |

### Summer
Expected crops (TNAU/ICAR): `green_gram, sesame`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram |
| canal | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |
| borewell | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |

---
## Tirunelveli (Southern Zone)
Soil: `loam` | Rainfall: 736mm | Variability: medium

### Kharif
Expected crops (TNAU/ICAR): `cotton, sorghum, groundnut, pearl_millet`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | Yes | rice_paddy, wheat, maize | None |
| canal | No | Yes | Yes | maize, finger_millet | None |
| borewell | No | Yes | Yes | rice_paddy, maize, finger_millet | None |

### Rabi
Expected crops (TNAU/ICAR): `sorghum, groundnut, sunflower`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | horsegram, mustard, black_gram | sunflower |
| canal | No | Yes | Yes | maize, horsegram | None |
| borewell | No | Yes | Yes | rice_paddy, maize | None |

### Summer
Expected crops (TNAU/ICAR): `green_gram, sesame`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram |
| canal | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |
| borewell | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |

---
## Virudhunagar (Southern Zone)
Soil: `loam` | Rainfall: 808mm | Variability: medium

### Kharif
Expected crops (TNAU/ICAR): `cotton, groundnut, sorghum`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | Yes | rice_paddy, wheat, maize | None |
| canal | No | Yes | Yes | maize, pearl_millet, finger_millet | None |
| borewell | No | Yes | Yes | rice_paddy, maize, pearl_millet | None |

### Rabi
Expected crops (TNAU/ICAR): `sorghum, groundnut, sunflower`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | horsegram, mustard, black_gram | sunflower |
| canal | No | Yes | Yes | maize, horsegram | None |
| borewell | No | Yes | Yes | rice_paddy, maize | None |

### Summer
Expected crops (TNAU/ICAR): `green_gram, sesame`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram |
| canal | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |
| borewell | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |

---
## Sivagangai (Southern Zone)
Soil: `loam` | Rainfall: 931mm | Variability: medium

### Kharif
Expected crops (TNAU/ICAR): `groundnut, sorghum, pearl_millet, cotton`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | Yes | rice_paddy, wheat, maize | None |
| canal | No | Yes | Yes | maize, finger_millet | None |
| borewell | No | Yes | Yes | rice_paddy, maize, finger_millet | None |

### Rabi
Expected crops (TNAU/ICAR): `sorghum, groundnut, sunflower`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | horsegram, mustard, black_gram | groundnut, sunflower |
| canal | No | Yes | Yes | maize, horsegram | None |
| borewell | No | Yes | Yes | rice_paddy, maize | None |

### Summer
Expected crops (TNAU/ICAR): `green_gram, sesame`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram |
| canal | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |
| borewell | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |

---
## Kanyakumari (High Rainfall Zone)
Soil: `loam` | Rainfall: 860mm | Variability: low

### Kharif
Expected crops (TNAU/ICAR): `rice_paddy, maize, sesame`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | Yes | Yes | green_gram, black_gram, wheat | None |
| canal | No | Yes | Yes | sorghum, pearl_millet, finger_millet | rice_paddy |
| borewell | Yes | Yes | Yes | sorghum, pearl_millet, finger_millet | None |

### Rabi
Expected crops (TNAU/ICAR): `rice_paddy, maize`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | Yes | Yes | horsegram, wheat, sorghum | None |
| canal | No | Yes | Yes | sorghum, groundnut, sunflower | rice_paddy |
| borewell | Yes | Yes | Yes | sorghum, groundnut, sunflower | None |

### Summer
Expected crops (TNAU/ICAR): `green_gram, sesame`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | rice_paddy, wheat, maize | green_gram |
| canal | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |
| borewell | No | Yes | Yes | pearl_millet, groundnut, sunflower | None |

---
## Nilgiris (Hilly Zone)
Soil: `loam` | Rainfall: 1920mm | Variability: low

### Kharif
Expected crops (TNAU/ICAR): `maize, sorghum`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | Yes | Yes | Yes | pearl_millet, finger_millet, groundnut | None |
| canal | No | Yes | Yes | rice_paddy, pearl_millet, finger_millet | None |
| borewell | No | Yes | Yes | rice_paddy, pearl_millet, finger_millet | None |

### Rabi
Expected crops (TNAU/ICAR): `maize, sorghum`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | No | horsegram, mustard, black_gram | None |
| canal | No | Yes | Yes | wheat, groundnut, sunflower | None |
| borewell | No | Yes | Yes | rice_paddy, wheat, groundnut | None |

### Summer
Expected crops (TNAU/ICAR): `maize`

| Irrigation | Top-1 Match | Top-3 Match | Top-5 Match | False Positives | False Negatives |
|---|---|---|---|---|---|
| rainfed | No | No | Yes | green_gram, rice_paddy, wheat | None |
| canal | No | No | No | pearl_millet, groundnut, sesame | None |
| borewell | No | No | No | pearl_millet, groundnut, sesame | maize |

