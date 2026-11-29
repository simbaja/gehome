from gehomesdk.erd import ErdCode, ErdEncoder
from gehomesdk.erd.values.laundry import (
    ErdSmartDispenseAdjustabilityOption,
    ErdSmartDispenseDosageType,
    ErdSmartDispenseFlowBucket,
    ErdSmartDispenseSubstanceType,
)


def test_smart_dispense_adjustability_decode_and_encode() -> None:
    encoder = ErdEncoder()
    raw = "000103"
    decoded = encoder.decode_value(ErdCode.LAUNDRY_WASHER_SMART_DISPENSE_ADJUSTABILITY_OPTION, raw)
    assert decoded == ErdSmartDispenseAdjustabilityOption(
        substance=ErdSmartDispenseSubstanceType.DETERGENT,
        bucket=ErdSmartDispenseFlowBucket.FLOW_RATE_BUCKET_TWO,
        dosage=ErdSmartDispenseDosageType.AUTO,
        raw_value=raw,
    )

    encoded = encoder.encode_value(
        ErdCode.LAUNDRY_WASHER_SMART_DISPENSE_ADJUSTABILITY_REQUEST,
        ErdSmartDispenseAdjustabilityOption(
            substance=ErdSmartDispenseSubstanceType.FABRIC_RINSE,
            bucket=ErdSmartDispenseFlowBucket.FLOW_RATE_BUCKET_ONE,
            dosage=ErdSmartDispenseDosageType.MORE,
        ),
    )
    assert encoded == "020002"
