import pandas as pd
import requests

def fetch_eurostat(
    dataset: str,
    filters: dict,
    format: str = "JSON",
    lang: str = "EN"
) -> dict:
    """
    Fetch data from the Eurostat API.
    
    Args:
        dataset:  Dataset code, e.g. "nrg_bal_c"
        filters:  Dict of query parameters. List values become repeated params.
        format:   Response format (default: JSON)
        lang:     Language (default: EN)
    
    Returns:
        Parsed JSON response as a dict
    """
    base_url = f"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset}"
    
    # Build params — requests handles repeated keys if you pass a list of tuples
    params = [("format", format), ("lang", lang)]
    
    for key, value in filters.items():
        if isinstance(value, list):
            for v in value:
                params.append((key, v))
        else:
            params.append((key, value))
    
    response = requests.get(base_url, params=params)
    response.raise_for_status()  # Raises an error for 4xx/5xx responses
    
    return response.json()

def eurostat_json_to_df(data: dict) -> pd.DataFrame:
    # Extract dimension order and sizes
    dims = data["id"]           # ['freq', 'nrg_bal', 'siec', 'unit', 'geo', 'time']
    sizes = data["size"]        # [1, 1, 11, 1, 1, 3]
    
    # For each dimension, build an ordered list of (index -> label)
    dim_labels = {}
    for dim in dims:
        categories = data["dimension"][dim]["category"]
        # Sort by index value to get ordered list of labels
        ordered = sorted(categories["index"].items(), key=lambda x: x[1])
        dim_labels[dim] = [code for code, _ in ordered]
        # dim_labels[dim] = [categories["label"][code] for code, _ in ordered]
        # if dim == "nrg_bal":
        #     dim_labels["sector_ids"] = [code for code, _ in ordered]
    
    # Compute strides (for converting flat key -> per-dimension indices)
    strides = []
    stride = 1
    for s in reversed(sizes):
        strides.insert(0, stride)
        stride *= s
    
    # Decode each key into a row
    rows = []
    for key_str, value in data["value"].items():
        key = int(key_str)
        
        # Recover each dimension's index from the flat key
        indices = []
        remainder = key
        for stride, size in zip(strides, sizes):
            idx = remainder // stride
            remainder %= stride
            indices.append(idx)
        
        # Build row dict
        row = {dim: dim_labels[dim][idx] for dim, idx in zip(dims, indices)}
        # row["sector_id"] = dim_labels["sector_ids"][indices[dims.index("nrg_bal")]]
        row["value"] = value
        rows.append(row)
    
    return pd.DataFrame(rows)
