/**
 * Analysis Service — Lightweight API Client (v10.1)
 * Delegates all calculation & explanation logic to the Python backend (/api/analyze).
 */
export async function runAnalysis(input, options = {}) {
    const parsedPh = (input.soilPh !== null && input.soilPh !== undefined && input.soilPh !== '')
        ? Number(input.soilPh)
        : null;

    const payload = {
        district: input.districtId,
        season: input.season,
        irrigation: input.irrigation,
        previous_crop: input.prevCropId || null,
        has_residue: Boolean(input.hasResidue),
        has_fertilizer: Boolean(input.hasFertilizer),
        soil_type: input.soilType || null,
        soil_texture: input.soilTexture || null,
        soil_drainage: input.soilDrainage || null,
        soil_ph: Number.isFinite(parsedPh) ? parsedPh : null
    };

    const response = await fetch('/api/analyze', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(payload),
        signal: options.signal
    });

    if (!response.ok) {
        const errorData = await response.json().catch(() => null);
        let friendlyMessage = `The recommendation service returned an error (HTTP ${response.status}). Please try again.`;
        if (errorData && typeof errorData.detail === 'string') {
            friendlyMessage = errorData.detail;
        } else if (errorData && Array.isArray(errorData.detail) && errorData.detail.length > 0) {
            friendlyMessage = errorData.detail[0]?.msg || friendlyMessage;
        }
        throw new Error(friendlyMessage);
    }

    return await response.json();
}
