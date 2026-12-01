import { District } from '../models/district_model.js?v=10.1';
import { Crop } from '../models/crop_model.js?v=10.1';

/**
 * Dataset Loader Service (v10.1)
 * Handles loading, versioning, fallback, and normalization of agricultural datasets.
 */
export async function loadDatasets(version = 'v10.1') {
    const urls = {
        crops: `/data/crops.json?${version}`,
        districts: `/data/districts.json?${version}`,
        climate: `/data/climate_constants.json?${version}`,
        soil: `/data/soil_rules.json?${version}`
    };

    let rawData = null;

    try {
        const [resCrops, resDist, resClimate, resSoil] = await Promise.all([
            fetch(urls.crops),
            fetch(urls.districts),
            fetch(urls.climate),
            fetch(urls.soil)
        ]);

        if (resCrops.ok && resDist.ok && resClimate.ok && resSoil.ok) {
            rawData = {
                crops: await resCrops.json(),
                districts: await resDist.json(),
                climate: await resClimate.json(),
                soil: await resSoil.json()
            };
        } else {
            throw new Error(`Static data fetch returned non-200 status`);
        }
    } catch (fetchErr) {
        console.warn("Direct static data fetch failed, falling back to /api/meta:", fetchErr);
        try {
            const metaRes = await fetch(`/api/meta?${version}`);
            if (metaRes.ok) {
                const meta = await metaRes.json();
                rawData = {
                    crops: meta.crops,
                    districts: meta.districts,
                    climate: meta.climate_constants,
                    soil: meta.soil_rules
                };
            }
        } catch (metaErr) {
            console.error("Meta fallback failed too:", metaErr);
            throw metaErr;
        }
    }

    if (!rawData || !rawData.districts || !rawData.crops) {
        throw new Error("Failed to load agricultural datasets");
    }

    // Normalize Data using Models with safety fallbacks
    const districts = rawData.districts.map(d => {
        try {
            return new District(d);
        } catch (e) {
            return {
                id: d.id,
                name: d.district || d.name,
                state: d.state || "Tamil Nadu",
                zone: d.agro_climatic_zone || d.zone || "Tamil Nadu",
                annualRainfall: d.avg_annual_rainfall_mm || d.annualRainfall || 800,
                soil: {
                    type: d.soil_type || d.soil?.type || "Alluvial",
                    drainage: d.soil_drainage || d.soil?.drainage || "Good",
                    texture: d.soil_texture || d.soil?.texture || "loam"
                },
                rainfallShares: d.seasonal_rainfall_share || {},
                tempAvg: d.seasonal_temp_avg || {},
                tempVariability: d.temp_variability_index || "medium",
                rainfallCV: d.rainfall_cv_percent || 25,
                dataQuality: d.data_quality_index || 1.0,
                source: d.source || "TNAU / IMD",
                getConfidenceScore() { return "High"; }
            };
        }
    });

    const crops = rawData.crops.map(c => {
        try {
            return new Crop(c);
        } catch (e) {
            return c;
        }
    });

    const datasets = {
        crops,
        districts,
        climate: rawData.climate,
        soil: rawData.soil
    };

    // Build Lookups
    datasets.cropLookup = {};
    datasets.crops.forEach(c => datasets.cropLookup[c.id] = c);

    datasets.districtLookup = {};
    datasets.districts.forEach(d => datasets.districtLookup[d.id] = d);

    return datasets;
}
