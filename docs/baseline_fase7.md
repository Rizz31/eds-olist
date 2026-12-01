# Baseline Freeze Fase 1-7 (`fase7-freeze`)

Dokumen ini membekukan kondisi file dan database setelah Fase 0-7 selesai.
Catatan penamaan: dokumen verifikasi Fase 0-6 di repo ini memakai nama `docs/verifikasi_fase0.md` s.d. `docs/verifikasi_fase6.md` serta `docs/governance.md` (menggantikan pola `docs/validitas_fase*.md`).

- Tanggal pencatatan: `2026-12-01T19:14:05.568454+00:00`
- Jumlah file beku: `86`
- Jumlah tabel baseline (`staging` + `dwh`): `21`
- Jumlah baris `dwh.dq_hasil`: `16`
- SHA-256 query terurut `dwh.dq_hasil` (`ORDER BY dq_id`): `ee571d7d4a0212741496a3ac3bd75389e26ffc7fcbf6a8c61c89f74987bb0da5`

## 1. Checksum SHA-256 File Beku

| Path | SHA-256 |
|---|---|
| `data/export/ambil_kandidat_validasi.sql` | `64d949b3e7443a54924c65bc98d1092e5224d6b691a26a826660d0af2e848164` |
| `data/export/ambil_sampel.sql` | `171a1fa392e6a335835e32748556eedc2d2a281391ab77ae08146e083ae3f9e8` |
| `data/export/dq_sebelum_sesudah.csv` | `0a52e24fe34dc6327c7f15c91eadf21a335c49e686840ccbdfab361d04891a6c` |
| `data/export/hasil_evaluasi_keluhan.csv` | `b386dc0215ab1b709a31ed2a74588d8c4f3f741893ab505805ad593fe27d009e` |
| `data/export/hasil_evaluasi_validasi.csv` | `c64c2935443cd2bfb28a34de5a106fa8712db22b047276947221e73829c974c4` |
| `data/export/kandidat_validasi.csv` | `2e5bc6d6f6649cd8da96de5751688bb7fe13f9f2d0f887e284852406b4e5f1f8` |
| `data/export/sampel_label_100.csv` | `446a88d0a95bac12217a38f4b85d3e663a9ff2e3a14f13e377b8a3b7d1b2fb2d` |
| `data/export/sampel_label_100_annotated.csv` | `16db56643db38acab543648f7bb2879409f7108bc8b905e95f17c130ffca85fd` |
| `data/export/sampel_validasi_100.csv` | `35dc0b2f8a90bccfd7da1e3df95c7d6099047d3f432d5e69d1d036fa3fe31b98` |
| `data/raw/CHECKSUMS.txt` | `05f2d329bd2cb493c3c1b2cef791d1426a55a16249c3a98da0ef8af6c1badebf` |
| `data/snapshots/bmkg/bandung_cipaganti.json` | `815518a6ee4bbc0834bd60817d9663e7a06670a23733ccc0f7114c30241f672f` |
| `data/snapshots/bmkg/bmkg_kemayoran_test.json` | `9990d7cb83b69de77adfd7cf81ab97bb30e6aff96376ded15acc84b8f567d5d2` |
| `data/snapshots/bmkg/makassar_maricaya.json` | `453b9677b2e875a52ea767b425868c9a9a394ce7b8aeb31308557a89f700ba04` |
| `data/snapshots/bmkg/medan_pasar_baru.json` | `b583750e49760b4fb174a4ddd4689f330903acd4263808ef3ffb201a0a5f1120` |
| `data/snapshots/bmkg/semarang_miroto.json` | `1f29b802b45b0a8cfbbc904109e4c987e03423aa0f1d906d9febf2aea95c7490` |
| `data/snapshots/bmkg/surabaya_pradah_kalikendal.json` | `d5c36e1521e6bb24104cd2e1f8ae3980897d372eef54a6597e38cb6dae279e4b` |
| `data/snapshots/open_meteo/raw/AC.json` | `2479721f0e62fc08e506bd557399db26bead9c8ef4fde943df1eeebfe6c15334` |
| `data/snapshots/open_meteo/raw/AL.json` | `86ceebd3a08b33a1cb87dc6803e492a54cb1b7c12ce883cf5ac6edd4736c3a15` |
| `data/snapshots/open_meteo/raw/AM.json` | `cee319cbbeca6e8077ea4a5a4f13d2f4d904e4b27fbeff60c47a140773098fff` |
| `data/snapshots/open_meteo/raw/AP.json` | `bb7969527156031c3eace70afbbac29601f3eb291c0175cb4c8f01930d192784` |
| `data/snapshots/open_meteo/raw/BA.json` | `7c248c7f68e5c8f7d282dd92fd00a3d2459aee47bb838faa54089696496a7536` |
| `data/snapshots/open_meteo/raw/CE.json` | `8a55a75fef8f6bb46966d785a8d63f24b3a58c73307448f77cb279af793cdc47` |
| `data/snapshots/open_meteo/raw/DF.json` | `046ba30a7802d58ca06253dff5efb70b5797a3aa838cbf327dd885ec4693bab9` |
| `data/snapshots/open_meteo/raw/ES.json` | `e8a0b752940b3916d6222b7536e05d7b23508ccbf35dbd16cd409d6b9d483360` |
| `data/snapshots/open_meteo/raw/GO.json` | `3e1bda3eb98b4c37de0f9d01f5688c7b48be3a08a882259a50b3658b683906a5` |
| `data/snapshots/open_meteo/raw/MA.json` | `38822ac7319f67a852c091ef08c7f03ffee2aec2ae427e47c137bf4d4e0fd46c` |
| `data/snapshots/open_meteo/raw/MG.json` | `c43c2421800aeea8271215eccd724a76de93d70c5a61a7963d590c8692b66057` |
| `data/snapshots/open_meteo/raw/MS.json` | `b854e74481a04e897c72e38f77131d716ae29b031fe55c602c601eb1e1f50cf6` |
| `data/snapshots/open_meteo/raw/MT.json` | `f998e66275d847da05ef4246f4b2a96f4e714804d6ad9569de3fb4585b338f88` |
| `data/snapshots/open_meteo/raw/PA.json` | `9b5971442162bbdeb21ab9b2aa5c88d171552b86b7e0d2c853ad82f4866185f4` |
| `data/snapshots/open_meteo/raw/PB.json` | `c8eaf7566a12132319af634ec86513595049c022d282b52e9fdb96652951b962` |
| `data/snapshots/open_meteo/raw/PE.json` | `48caaa24b6a14e375dc7009c7223e37e737cdb73e1427874813bb27deea40c32` |
| `data/snapshots/open_meteo/raw/PI.json` | `7180da70169f8c185449b8c35e091d0ab8f7ad40a31e35cfe72cdf9102ed39cf` |
| `data/snapshots/open_meteo/raw/PR.json` | `ca933b6320a32c3c27637009b9cd10d90fc38fbc281424f432f27b106774c306` |
| `data/snapshots/open_meteo/raw/RJ.json` | `9a9dfaa09a280ef96e92571934bf79bc94e3f3383d21f9e1a8baddcdf1cf811f` |
| `data/snapshots/open_meteo/raw/RN.json` | `66efe48143c4f784eecc6fbfec825401051890746666016ba1df44fee74146df` |
| `data/snapshots/open_meteo/raw/RO.json` | `24cf3eaf13d9a2e52edfb070da25b2ea4ffa1f0ea6329e52b157daad768f6256` |
| `data/snapshots/open_meteo/raw/RR.json` | `e804cb2b24115051ce21765c1edbbdf11ed0613729b971d8c060c7c267f3a1a7` |
| `data/snapshots/open_meteo/raw/RS.json` | `7829f8d4e2a51ede8798a775038d2dfb23a6cd1fb59aae41611b7cd8fb09457e` |
| `data/snapshots/open_meteo/raw/SC.json` | `278064eb946d50e635bcd53529b5e491d69e21827777bd3d092d8b2b137114c8` |
| `data/snapshots/open_meteo/raw/SE.json` | `764302770940d12677a7def3116f9b913f4e8be02826ae0bd88005337943cb24` |
| `data/snapshots/open_meteo/raw/SP.json` | `c0decbcba12af98c07008510390ac581e152d6994739518e6bb2445dbeab5c61` |
| `data/snapshots/open_meteo/raw/TO.json` | `02e78bd1b375d87e645e278233f19ec0446f7ad2c9d90d2c2577e62c1fef95ce` |
| `data/snapshots/open_meteo/sao_paulo_2018_01.json` | `722f15e079ec3a952a7c7d0eedb3ed3e7a74417aeb62badd0a1714365e5f87b6` |
| `data/snapshots/open_meteo/weather_daily.csv` | `7b3df2459f80089741454233cb6ea0e6531db3f5be5174e929c652247e302efd` |
| `data/snapshots/open_meteo/weather_daily_candidate_20261201_124654.csv` | `7b3df2459f80089741454233cb6ea0e6531db3f5be5174e929c652247e302efd` |
| `data/snapshots/open_meteo/weather_manifest.json` | `6d37cc80dbbb394649b671abb6063aecb2784dec0fe3137e36d11804edf9f67c` |
| `data/snapshots/open_meteo/weather_manifest_candidate_20261201_124654.json` | `4e3a89516d91eda4b758dff2d44889303d92745c6335f9a499980e93d4bfa0d1` |
| `docs/governance.md` | `bcc15c30096e6dbbd64c11f743445281cd3e856c3a2c56447c92a85f295186f3` |
| `docs/verifikasi_fase0.md` | `7ad02af76beffdd1cf2710615771e4480756482c1620f7bceda9df3838ec7426` |
| `docs/verifikasi_fase1.md` | `75a72bd261a53ba503abb8ab3d6d4c64fca090545c8898173000c1d9a017ee67` |
| `docs/verifikasi_fase2.md` | `0538617ac671e219f241e1317defd923605dbe1bb6afe2579c9057ea841f9b0d` |
| `docs/verifikasi_fase3.md` | `42f10681fee52059657c81123ed463c6206e7f5b20cab7a079d037d10e3a670f` |
| `docs/verifikasi_fase4.md` | `00d7d52c46f626db347b38285f095f9d0dd7780774c49d1f54dc3db4aab337b9` |
| `docs/verifikasi_fase5.md` | `3a0e755090c7343d1f19bffe789694a036da274dae921bfc55c6141958463291` |
| `docs/verifikasi_fase6.md` | `b7ba0a768d84b8e3ad774add68206b0253302d120adede863d7f53a6d3396fc9` |
| `dq/rules.yml` | `de5f7b6c3a0e585bed4c282cf8a95cb6c21115e3a26dae777d4845c5c4a7e3e7` |
| `dq/run_dq.py` | `315d22a94f69b4ce92b6fc7f6c0caa89a756ca2349b5bd932370163d7d1fd0d6` |
| `etl/annotate_keluhan_sample.py` | `b4649f8c56554b32c5b6cb249235c0432466b5283fe069db8e4f62f909fecd2e` |
| `etl/annotate_validasi_batch1.py` | `44a8427cc1196628dc3b084a49cd9bbb4af08a884190838a48f134a816062628` |
| `etl/annotate_validasi_batch2.py` | `8723de5ff93f3dba097d504475b7b10263d027329fa006d4c681ae3f51e4c149` |
| `etl/annotate_validasi_batch3.py` | `df9b52a8d1c916400ed77d5543d33f048545ebf6a25b009d5f40514a56a54d44` |
| `etl/annotate_validasi_batch4.py` | `6611d03febf0c78040f747a1a822667c943fe0910b93c45a64a5fa6aeab8e40e` |
| `etl/evaluate_keluhan.py` | `152fa52af47602c6ab23bd739931cd57f653e5d51eecf81dcb889ecfe024c6ba` |
| `etl/evaluate_keluhan_validasi.py` | `b5340bddc7901fe81e76f105a18fbdaa997fd83e763143aacc6f56cd6ccc8b37` |
| `etl/extract_csv.py` | `d3f2dc2ab85a65de2e3e9e892244f6cf80456381fa307b0b82379a3418f1bef4` |
| `etl/extract_weather.py` | `fd904055e2e6b24a83e4b0dfadce89f9e09ee49ce50cbf60f5f8117485506dbd` |
| `etl/load_staging.py` | `ef9821c93fe423b49beaecde02dc1702e51a72d4b8ba2539f06ddd372c555091` |
| `etl/load_weather.py` | `af0c0b9e322512d105c9ac5e151ca19e7407f9fbde448716e6e0f06af438e99b` |
| `etl/retention_test.py` | `b7ded34d33ffb159fe44c0d5810ed3e3013530f2614f71473ba3b8b54ddad4f6` |
| `etl/sample_validasi_independen.py` | `f4a1353e2625824cb319e9dfe5dd7b2dd73bb9458b0903f7d3f41cbbce7b8605` |
| `etl/set_role_passwords.py` | `59a8bf2e423b24af9ebf23aef25cbd28418c35d10c20b7c1af40fa92e55e866c` |
| `sql/00_schema.sql` | `393f8349960f86c88d6d9abfb36e0253aed50e42aaf78b81c0851bd885ecc9c4` |
| `sql/10_staging.sql` | `6d35f1eb673257adb55e0fb3eada32a80ae781b44235847d77fe24cfba29e347` |
| `sql/20_audit_fase4.sql` | `5839dd8b2e05ca0a97068eaf34eeba62825bb70c7f49b1bdafe5c778ddcdd7ed` |
| `sql/30_dwh.sql` | `26a8ed71f56814ed8c0ef90a0676a36bc57be38221eddff32de6eefc2f243878` |
| `sql/40_dq.sql` | `e9eda2ff0a3c8bc09aa5e707ef18f78836a8844278268d3d8c16da0cd50e4ab3` |
| `sql/40_transform_fase4.sql` | `c7def71c425e4bac6f64fd538ae603471a6128bcf3a308d160d5ec75cc395591` |
| `sql/45_fix_dim_tanggal_fase4.sql` | `31fe1ff0a4383c154bda841bb6071de65bb9f32cffbef5f20fbe716ea95c331c` |
| `sql/46_extend_dim_tanggal_source_fase4.sql` | `e859bc917716b22d467993b311b3300017c10758d36fa85919bec6190411dd7b` |
| `sql/50_roles.sql` | `6285fe105a899f818229dc21436e16c66f02cb1538be48a6868886655bbb8a79` |
| `sql/50_verify_fase4.sql` | `2ff98e3e6cfddba9f539d9744926e997ebc4c7aa4e67dfb180fa9bd26d42f925` |
| `sql/50_verify_fase4_backup.sql` | `9279122dc0ed13849f8ec80ac15fdf98ca0354b4f650ae3b9448b3c1d9475aed` |
| `sql/51_metadata_catalog.sql` | `ace1792771ef147547782d8db267cae3e174c41fad804814bddbfcb8d0f1c671` |
| `sql/60_apply_keluhan_fase5.sql` | `e1057219c3d4eabf51d8bb353ac8268abd7c520685cbaa983178fe164dff6ae1` |
| `sql/61_verify_fase5.sql` | `99f85c60ef3900bc1edc311531cb43be4b90e1d74540e3641b44b04f1530b2ff` |

## 2. Jumlah Baris Tabel Skema `staging` dan `dwh`

| Tabel | Jumlah Baris | Aturan Freeze |
|---|---:|---|
| `dwh.bridge_pengiriman_produk` | 110189 | EXACT (== baseline) |
| `dwh.dim_lokasi` | 27 | EXACT (== baseline) |
| `dwh.dim_pelanggan` | 99441 | EXACT (== baseline) |
| `dwh.dim_penjual` | 3095 | EXACT (== baseline) |
| `dwh.dim_produk` | 32951 | EXACT (== baseline) |
| `dwh.dim_tanggal` | 800 | EXACT (== baseline) |
| `dwh.dq_hasil` | 16 | EXACT (== baseline) |
| `dwh.fact_cuaca_harian` | 20898 | EXACT (== baseline) |
| `dwh.fact_pengiriman` | 96470 | EXACT (== baseline) |
| `dwh.meta_katalog` | 182 | EXACT (== baseline) |
| `staging.bmkg_forecast_raw` | 0 | APPEND_ONLY (>= baseline, pengecualian poller BMKG) |
| `staging.olist_customers` | 99441 | EXACT (== baseline) |
| `staging.olist_geolocation` | 1000163 | EXACT (== baseline) |
| `staging.olist_order_items` | 112650 | EXACT (== baseline) |
| `staging.olist_order_payments` | 103886 | EXACT (== baseline) |
| `staging.olist_order_reviews` | 99224 | EXACT (== baseline) |
| `staging.olist_orders` | 99441 | EXACT (== baseline) |
| `staging.olist_products` | 32951 | EXACT (== baseline) |
| `staging.olist_sellers` | 3095 | EXACT (== baseline) |
| `staging.product_category_name_translation` | 71 | EXACT (== baseline) |
| `staging.weather_raw` | 20898 | EXACT (== baseline) |

## 3. Baseline `dwh.dq_hasil`

- Query: `SELECT dq_id, run_id, checked_at::text, schema_name, table_name, rule_code, rule_description, severity, status, records_checked, records_failed, details::text FROM dwh.dq_hasil ORDER BY dq_id`
- Jumlah baris: `16`
- SHA-256 hasil query terurut: `ee571d7d4a0212741496a3ac3bd75389e26ffc7fcbf6a8c61c89f74987bb0da5`
