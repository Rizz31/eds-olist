```mermaid
erDiagram
    DIM_PELANGGAN ||--o{ FACT_PENGIRIMAN : melakukan
    DIM_PENJUAL ||--o{ FACT_PENGIRIMAN : penjual_utama
    DIM_TANGGAL ||--o{ FACT_PENGIRIMAN : tanggal_beli
    DIM_TANGGAL ||--o{ FACT_PENGIRIMAN : tanggal_serah_kurir
    DIM_TANGGAL ||--o{ FACT_PENGIRIMAN : tanggal_tiba
    DIM_TANGGAL ||--o{ FACT_PENGIRIMAN : tanggal_estimasi
    DIM_LOKASI ||--o{ FACT_PENGIRIMAN : lokasi_pelanggan
    DIM_LOKASI ||--o{ FACT_PENGIRIMAN : lokasi_penjual

    FACT_PENGIRIMAN ||--o{ BRIDGE_PENGIRIMAN_PRODUK : memiliki_item
    DIM_PRODUK ||--o{ BRIDGE_PENGIRIMAN_PRODUK : produk

    DIM_LOKASI ||--o{ FACT_CUACA_HARIAN : lokasi_cuaca
    DIM_TANGGAL ||--o{ FACT_CUACA_HARIAN : tanggal_cuaca

    DIM_PELANGGAN {
        bigint customer_key PK
        text customer_id UK
        text customer_unique_id
        text zip_code_prefix
        text city
        text state
        bigint location_key FK
    }
    DIM_PENJUAL {
        bigint seller_key PK
        text seller_id UK
        text zip_code_prefix
        text city
        text state
        bigint location_key FK
    }
    DIM_PRODUK {
        bigint product_key PK
        text product_id UK
        text category_name
        text category_name_english
        numeric weight_g
    }
    DIM_TANGGAL {
        int date_key PK
        date tanggal UK
        smallint tahun
        smallint bulan
        smallint hari
    }
    DIM_LOKASI {
        bigint location_key PK
        text location_code UK
        text zip_code_prefix
        text city
        text state
        numeric latitude
        numeric longitude
    }
    FACT_PENGIRIMAN {
        text order_id PK
        bigint customer_key FK
        bigint seller_key FK
        int tanggal_beli_key FK
        int tanggal_serah_kurir_key FK
        int tanggal_tiba_key FK
        int tanggal_estimasi_key FK
        bigint lokasi_pelanggan_key FK
        bigint lokasi_penjual_key FK
        integer delay_days
        boolean is_late
        numeric jarak_km
        numeric review_score
        boolean ada_keluhan_pengiriman
        numeric precip_transit_mm
        integer hari_hujan_transit
        numeric angin_maks_transit
    }
    BRIDGE_PENGIRIMAN_PRODUK {
        text order_id PK,FK
        bigint product_key PK,FK
        integer order_item_id PK
        numeric price
        numeric freight_value
    }
    FACT_CUACA_HARIAN {
        bigint weather_key PK
        bigint location_key FK
        int date_key FK
        text source_name
        numeric precipitation_mm
        numeric temperature_mean_c
        numeric wind_speed_max_kmh
        timestamptz fetched_at
    }
    DQ_HASIL {
        bigint dq_id PK
        text run_id
        text rule_code
        text severity
        text status
        jsonb details
    }
    META_KATALOG {
        bigint catalog_id PK
        text schema_name
        text table_name
        text column_name
        text data_type
        text source_name
    }
```
