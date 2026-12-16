import uuid
import pandas as pd


EXCEPTION_SOURCES = {
    "CHURNED_SAN": "churned",
    "ADDED_SAN": "added",
    "DUPLICATE_CM_SAN": "dup_cm",
    "DUPLICATE_PM_SAN": "dup_pm",
    "NULL_SAN": "null_san",
    "ADJUSTED_KW_CHANGE": "kw_diffs",
    "UNMAPPED_CMH": "unmapped_cmh",
}

EXCEPTION_DETAILS = {
    "CHURNED_SAN": "churned",
    "ADDED_SAN": "added",
    "DUPLICATE_CM_SAN": "dup_cm",
    "DUPLICATE_PM_SAN": "dup_pm",
    "NULL_SAN": "null_san",
    "ADJUSTED_KW_CHANGE": "Historical value preserved; recalculated value differs",
    "UNMAPPED_CMH": "No matching Base SKU or F2/F3 reference mapping",
}


COLUMN_MAP = {
    "Customer Name": "customer_name",
    "Customer Number": "customer_number",
    "Commercial Model": "commercial_model",
    "Commercial Model Helper": "commercial_model_helper",
    "Service Asset Number": "service_asset_number",
    "Bill Qty": "bill_qty",
    "Adjusted kW": "adjusted_kw",
    "Base SKU": "base_sku",
    "Data Center": "data_center",
    "Gross Power MRR": "gross_power_mrr",
    "Prior Adjusted kW": "pm_adjusted_kw",
    "Calculated Adjusted kW": "calculated_adjusted_kw",
}


OUTPUT_COLUMNS = [
    "reporting_month",
    "eda_guid",
    "exception_type",
    "customer_name",
    "customer_number",
    "commercial_model",
    "commercial_model_helper",
    "service_asset_number",
    "bill_qty",
    "adjusted_kw",
    "base_sku",
    "data_center",
    "gross_power_mrr",
    "pm_adjusted_kw",
    "calculated_adjusted_kw",
    "exception_detail",
    "source_eda_guid",
]


def build_exception_frame(res, month, run_id):

    frames = []

    for exception_type, attribute in EXCEPTION_SOURCES.items():

        source = getattr(res, attribute, None)

        if source is None or source.empty:
            continue

        df = source.copy()

        # Preserve the SAN even when only the internal key exists.
        if "_SAN_" in df.columns:
            if "Service Asset Number" not in df.columns:
                df["Service Asset Number"] = df["_SAN_"]
            else:
                df["Service Asset Number"] = (
                    df["Service Asset Number"]
                    .combine_first(df["_SAN_"])
                )

        # Adjusted kW differences use their own source columns.
        if exception_type == "ADJUSTED_KW_CHANGE":
            df["Adjusted kW"] = df["Prior Adjusted kW"]

        df = df.rename(columns=COLUMN_MAP)

        df["reporting_month"] = month
        df["exception_type"] = exception_type
        if "eda_guid" in df.columns:
            df["source_eda_guid"] = df["eda_guid"]
        df["eda_guid"] = run_id

        # df["eda_guid"] = [
        #     str(uuid.uuid4()) for _ in range(len(df))
        # ]

        df["exception_detail"] = EXCEPTION_DETAILS[exception_type]

        df = df.reindex(columns=OUTPUT_COLUMNS)

        frames.append(df)

    if not frames:
        return pd.DataFrame(columns=OUTPUT_COLUMNS)

    return_df = pd.concat(frames, ignore_index=True)
    return_df = return_df.drop(columns=['run_id'], errors='ignore') #drop eda_guid from churned records

    return return_df