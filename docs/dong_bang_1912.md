# Bản kê đóng băng dữ liệu (19/12/2026)

**Từ 19/12/2026 dữ liệu không cập nhật nữa.** Mọi số trong báo cáo lấy từ bản đóng băng này: Silver run `20261213_022504_307584`, Gold lượt `20261213_021701`, **ngày mốc dữ liệu 11/12/2026** (ngày đăng kết quả lớn nhất trong bảng giao dịch). Lịch chạy tự động bị tắt (xem mục 1).

Lý do ngày mốc 11/12 mà không phải 12/12: 11/12 là `published_date` lớn nhất của Gold, các view Gold và mọi phép kiểm SQL đã tính theo ngày này; 12/12 chỉ là ngày dữ liệu ghi trong `etl.etl_run_log` (ngày crawl đến), nên trước đây Power BI lấy mốc lệch một ngày so với SQL.

## 1. Tắt lịch chạy

Task `\EGP\run_pipeline` (Chủ nhật 02:17, `scripts\run_pipeline.ps1`). Nếu để bật, lượt Chủ nhật 20/12 02:17 sẽ crawl và nạp lại Gold, làm lệch bản đóng băng. Tắt (PowerShell):

```powershell
Disable-ScheduledTask -TaskPath '\EGP\' -TaskName 'run_pipeline'
Get-ScheduledTask -TaskPath '\EGP\' -TaskName 'run_pipeline' | Select-Object TaskName, State   # State phải là Disabled
```

**Đã kiểm 19/12/2026:** `State = Disabled`; lần chạy cuối 13/12/2026 02:17, kết quả 0 (thành công); `NextRunTime` vẫn hiện 20/12 nhưng task đã tắt nên không chạy.

Bật lại (chỉ khi cố ý mở đóng băng): `Enable-ScheduledTask -TaskPath '\EGP\' -TaskName 'run_pipeline'`. Cũng ghi ở `docs/gold_setup.md`. Chạy tay `run_pipeline.ps1` cũng làm đổi Gold và Silver: đừng chạy khi còn cần đối chiếu với bản đóng băng.

## 2. Phiên bản mã và dữ liệu

| Mục | Giá trị |
|---|---|
| Commit cơ sở (mã nguồn đã kiểm lần cuối, tag `v1.0`) | `330e3d5` |
| Bản đóng băng | commit chứa tệp này, gắn tag `v1.1` |
| Silver | run `20261213_022504_307584`, 190 tệp Parquet, 1.041.138 dòng (`reports/silver/equipment_run_20261213_022504_307584.json`) |
| Gold | lượt `20261213_021701`, 1.041.138 dòng fact; reconcile `20261213_023011` `passed_swapped` (`reports/gold_load/reconcile_20261213_023011.json`) |
| Ngày mốc dữ liệu | 11/12/2026 |
| Nhật ký chạy | `etl.etl_run_log`: lượt thành công gần nhất kết thúc 13/12/2026 02:36 |

## 3. Mã băm bộ luật (mã nguồn và cấu hình)

SHA-256 của từng tệp git theo dõi trong `config/`, `sql/`, `src/`, tính trên nội dung đã commit (không phụ thuộc kiểu xuống dòng của máy). **Mã băm bộ luật** = SHA-256 của danh sách `<sha256>  <đường dẫn>` đã sắp xếp theo đường dẫn, mỗi dòng kết thúc bằng `\n`. Mã này khác `rules_sha256` trong báo cáo run Silver (mã băm nội bộ của pipeline về bảng luật).

Mã băm bộ luật: `7a89fa41809a60a01f664584954f3311fa61e6697b954ba51f8bbc7e13bd905f`

| Tệp | SHA-256 |
|---|---|
| `config/alias_representative_rules.json` | `1d705670118704a95c6943f650f7ca03281b80fadfcaa9f4075783628571635f` |
| `config/display_labels.csv` | `6730803484f440fdea97b767a0441d26d12bde2b0aed7ecd76c81ee30a8b7c47` |
| `config/display_rules.csv` | `bb02e01414e8be84f407b545767ea6c58337a13e5a65b51f49ff07e1221ed989` |
| `config/identity_rules.json` | `e4a860c7d1d3d4c18114db42c3d637c75461eb758ac1c3d5547e4183f57c36ac` |
| `config/loai_hang_dau_danh_tu.csv` | `57a94c428754ab1ef86a873a0f6a2b70e64045cfa132c99157e03eea1ecfe96c` |
| `config/loai_hang_dau_danh_tu_chan.csv` | `b64c33eb3601aa019117f0f6ddbdce166b96a8155fbc5217f9c360285e9ad19b` |
| `config/loai_hang_linh_vuc.csv` | `dd749e27699964fa790a42c1a16e74c81875af956b73fa6b520bdc1fd381c796` |
| `config/loai_hang_muc_khong_phai_chat.csv` | `2e1ed021fd15f7864af6dbf583ef510945f0c38849a78da4fb20a2ac7e207eb2` |
| `config/loai_hang_nhieu_chat.csv` | `3b2403cf99798d8d1a995dc45a98832642c54a948fbef7b46f35eade03983e2a` |
| `config/loai_hang_nhom_dau_danh_tu.csv` | `afd04971f381ec59b820a01b3cfbfa5efb5f17ca64965729a091942d1c0c1941` |
| `config/loai_hang_phu_dinh.csv` | `f29924db7ae14ac9928d739e373aca338c00c1c09f35812e63e5b32661a25bc6` |
| `config/loai_hang_phu_kien.csv` | `33f00c1e8bca00d0ae2c56e9cba729282adab325d48a8093e1b9c95b092e42e1` |
| `config/loai_hang_rules.csv` | `2eed68715d38f42bb8f2ba4f532e75308be5a5f2f899a51cd0260ddfe4132321` |
| `config/loai_hang_tach_camel.csv` | `ffb04ca2af484a02b7bb05a2dd3fb06156f731a73365dd867bd678425d11bcfc` |
| `config/loai_hang_truc.csv` | `70183408e9ffeff252a3d7e829cb1574d77f7be87bcb5f0af8e83b34a6f0d8b9` |
| `config/loai_hang_tu_chung.csv` | `d52a655e5bb8680f2fedaf555cdf528332d24efcb4a6f69a81859a186f02c874` |
| `config/loai_hang_tu_mo_dau.csv` | `e0775bb3064fb3eb7b9263c3e95afed737e61d76599dd5f8c171e7d7919c093a` |
| `config/loai_hang_tu_pho_bien.csv` | `f103b5aec4cc9aca3cf3e1d8699a18e6872815a1af001999c48b0edcb97e87de` |
| `config/loai_hang_tu_viet.csv` | `8f081f0c76f7fc03a88bc659c19a8b5aa7894fd2c671d06dde98a2c79d89e417` |
| `config/manufacturer_aliases.json` | `48a6cf97695b94b880a1d9cba4b301ecba4b82a9ec5902b883b34266f1b1793b` |
| `config/manufacturer_display_overrides.csv` | `f2e2de4b3737369ca37fb224f09a4f657c087b376c25c1f767bec522c63a32cb` |
| `config/nhom_phu_luc_ten.csv` | `bde69697b2ef2eebc07ecd43dc3062cb042d588da5dab02a88708b6f588fc463` |
| `config/origin_regions.csv` | `82794becc9aa4fc1b8ebc6d2a775a2f0ab8465466ad2ca9f7a1409dfde678655` |
| `config/origin_rules.json` | `2915c8afeac3e88d6472f44c257971021922b3584701c8594ae581d016b4b09a` |
| `config/payload_template.json` | `caff980011850ae2a6a2ba1451621d4529b9d3c3da40d1a381bfbcbf752fc2f2` |
| `config/product_group_rules.json` | `c91a03fcf3353d70bbedea556cb2751a17f1f640718a81106fa2724fc8c66966` |
| `config/reference/bhyt_phu_luc_01.csv` | `524bd6b4b872e2bc38d4008ab573ee14c321c3fe100a1595678dd0ad2adb8d0f` |
| `config/reference/tinh_cu_moi.csv` | `fd171bd60935047ebd54e16300d65b48a1d8c1c92a40898acb924dbeef45185c` |
| `config/review_decisions.csv` | `8667bc198f58c7ea3c5300e76536ec711bc02b98319eec04af27e8545695d8f6` |
| `config/unit_equivalence_rules.json` | `9049cce04a48d2a53e9846248ed60bc13b1e64b94e369dfdaf9990e89d60859e` |
| `config/units_rules.json` | `c6aae528b408453cae9c435e28876fc0d7b8fa47a75a0533074b515998cb2fd3` |
| `sql/gold/01_schema.sql` | `a2b162d0d70adc41f61163f011f17a91e951c4256b33e144c2c2a147bfba7067` |
| `sql/gold/02_tang3.sql` | `f27f1c23242042343453529e4dbc350304ba549782f4f6a4ae2edd3bcc33ac0f` |
| `sql/gold/03_loai_hang.sql` | `104015e695abea57aec201898803819a1b13d4392bfa7afab6d529f83d17d04f` |
| `sql/gold/04_etl_run_log.sql` | `d39a327cc9380b2a36075b413d7ebe9f885388d2be982aa41120d18de1e801af` |
| `sql/gold/05_powerbi.sql` | `806f9f1abbcf104fc079ce648782d39f10d41f1c9aef831121837c66a363e5b1` |
| `src/checkinvalid.py` | `19ccad97388e8c70e0d43aa19e36c92d0583eae69e4488e4c05eb406a322cb32` |
| `src/contracts_crawl.py` | `a222c360d212057007fcd8942e1f84014375cc38b1defdeb771e91f53b0206da` |
| `src/contracts_equipment_coverage.py` | `62e325887f8d88ab2e62428deeedb41121d48f2f2869b102821613e01ce90818` |
| `src/contracts_progress.py` | `cb63e435ade67ceb7fc050e5b971abcba7f5dbc10bcfee93aeb0812bcd34fa89` |
| `src/display_clean.py` | `fe5bcb5d83cf1f45231c301f1eaa83ed203e41cf0e98a95f6275e4c818646e77` |
| `src/display_names.py` | `ce4bc6233ed7a3eea692b528289030ddb8afba36e98c8a35cded67aa6cbdc4e4` |
| `src/equipment_normalization/__init__.py` | `d53807bf9a2ed26308f92f96e216846087ffbaaec84a0d1705b0e5406de47b38` |
| `src/equipment_normalization/identity.py` | `07e414977358a7c886916662bce484345d2212e5a7d5b05575083361f4b74677` |
| `src/equipment_normalization/identity_fixes.py` | `bdf0966142301a75ef871abee7d9d11bf555b31802e01e63460438012ab9d3ca` |
| `src/equipment_normalization/origins.py` | `954cb8fe370f051ca5fdb990a17a33cc37ab05a3737659e27dbc7e4ab3aa3190` |
| `src/equipment_normalization/product_groups.py` | `5833c8280f364dfb3398eab9bfbd733eb364ef56eeb2767af0b36aad5a8c6887` |
| `src/equipment_normalization/review_decisions.py` | `685d2ffd2cccd73c289df3c56b40089ece0844b50029494e5ab3381cd97ffb23` |
| `src/equipment_normalization/units.py` | `437d92ed995d61dbc8d2bdac4b2189fda7ab6de6156a2fb5dabdce75d24703be` |
| `src/equipments_crawl.py` | `35077e98d8881cc59ecd01ffb5b4e0b390f0d3675df4de345bf944da5329208f` |
| `src/equipments_identity_profile.py` | `b5b050d949f78a809f2a0d55b1182fddb35ffd523f6d8f2800d14865c6919515` |
| `src/equipments_profile.py` | `7c271ed28d551f2c00407d9b0e079acb9e51565d08f08d8c1a742f74d7c2336c` |
| `src/equipments_silver.py` | `3ca524f345d9f4fc913e80fcf229cc9099507ac2d34c23650e593a3d1ade17f0` |
| `src/gold_load.py` | `a25984a376040be60d422444faa52a842b6c7d63d712f6d8f0c8d4875ce31522` |
| `src/inspect_bronze.py` | `17c19923ba07d3e0050577b143233c5ad87d7560d8f6f052303b5d044be75b2d` |
| `src/investors_crawl.py` | `108a783ea2a5e7861d6ecd4d211b2cb14b4e1c3984e159c420a40e2eb8d11e58` |
| `src/list_label.py` | `eefd9addb7a50449f29af1a1cc825afc7092ae067243653168fe50f67917ae5d` |
| `src/loai_hang.py` | `ad0993666dee15d5d5d31bdf25ee92c8b41127f6e77b9b695345a1e1131a175c` |
| `src/loai_hang_gia.py` | `d4f6c1f8708811cc326043ad9ba28fd5baa68d64054ccbd45595a46f54f1a590` |
| `src/loai_hang_hua.py` | `1401b3872ca5a7dcbaa71ed779f098e8958d5b0318a0499634ca272783f99e3f` |
| `src/project_paths.py` | `0d94f49caa4f8f3485158b54c4aceb62056c158160e9b97002daed80b429e635` |
| `src/review_decisions_stale.py` | `7b7552b9522be36bf76d37794b0ef001793dc0d2d155798dedb361ede24df836` |
| `src/run_pipeline.py` | `3553ab72aaf2a77cd6537f0dce5877749692d66173b8223d509e02a163b18e30` |

Số tệp: 63

Không nằm trong mã băm này: `tests/`, `powerbi/`, `docs/`, `reports/`, `scripts/`.

## 4. Tệp Parquet của Silver

| Tệp Parquet | Số dòng | SHA-256 |
|---|---:|---|
| `data/silver/equipments/year_2023/month_1/equipments_2023-01-01_2023-01-08.parquet` | 0 | `9a3e4e3bf0a67800749f1db4429adacb2f310799ccd945dfb5aed62e0aba7c13` |
| `data/silver/equipments/year_2023/month_1/equipments_2023-01-09_2023-01-16.parquet` | 0 | `9a3e4e3bf0a67800749f1db4429adacb2f310799ccd945dfb5aed62e0aba7c13` |
| `data/silver/equipments/year_2023/month_1/equipments_2023-01-17_2023-01-24.parquet` | 0 | `9a3e4e3bf0a67800749f1db4429adacb2f310799ccd945dfb5aed62e0aba7c13` |
| `data/silver/equipments/year_2023/month_1/equipments_2023-01-25_2023-01-31.parquet` | 80 | `52eead63680d5b6f4eff95460fe85cbd288c3fa1049353c559f1d1fb5f64b221` |
| `data/silver/equipments/year_2023/month_10/equipments_2023-10-01_2023-10-08.parquet` | 5338 | `37e7351b20a950b0ed86beb2850bb1f4f589863fa5a3b6504e5ecc96bb46ada2` |
| `data/silver/equipments/year_2023/month_10/equipments_2023-10-09_2023-10-16.parquet` | 6687 | `c56ca48f736c89cd2313827f88183fff09d08ec6ac9d69cdac1696f65f608727` |
| `data/silver/equipments/year_2023/month_10/equipments_2023-10-17_2023-10-24.parquet` | 5347 | `edc0a40e9f850b4734a55839c477e7c95b45dc19e8a488c4d439b420cc229483` |
| `data/silver/equipments/year_2023/month_10/equipments_2023-10-25_2023-10-31.parquet` | 5676 | `3f4cf97ad543c8f301db5414b049c5e23b18aaac971a931911ed05fbf9c4bc1b` |
| `data/silver/equipments/year_2023/month_11/equipments_2023-11-01_2023-11-08.parquet` | 5060 | `a59f3734608b7e164d9e885bd17057f401bc7b62d33725fc023136ac5455e37e` |
| `data/silver/equipments/year_2023/month_11/equipments_2023-11-09_2023-11-16.parquet` | 6693 | `7b29ed19608bfcbd131619b1c7f02da87df622ce6f7ac552d9f330bf12bf8fde` |
| `data/silver/equipments/year_2023/month_11/equipments_2023-11-17_2023-11-24.parquet` | 6887 | `f97b8155e9ff191e475ed4c83c5fc7f0ee841af453b5172b81f0fdea8ecdcdf2` |
| `data/silver/equipments/year_2023/month_11/equipments_2023-11-25_2023-11-30.parquet` | 4685 | `c270c56be044dc2d5c58cbcbc4146bdaf51d5217adf36adcdc0b28ea92122495` |
| `data/silver/equipments/year_2023/month_12/equipments_2023-12-01_2023-12-08.parquet` | 11121 | `af87c4d6cde36a6b77315c358f3f9a349d46113a4dd49fc00fd2e520a2024bcd` |
| `data/silver/equipments/year_2023/month_12/equipments_2023-12-09_2023-12-16.parquet` | 7618 | `6d72e8e00ba3e8f3caa3c82b38732a8d492c3a1cfc34c9322266b9ab19e31862` |
| `data/silver/equipments/year_2023/month_12/equipments_2023-12-17_2023-12-24.parquet` | 8462 | `bf6713eea927c7ab956f882b2b6a7b110fff11ae8e20b714f483c24a3bc8ff1a` |
| `data/silver/equipments/year_2023/month_12/equipments_2023-12-25_2023-12-31.parquet` | 8628 | `72048dd9769417f205298ad374852bea3bee407552e824de111f25894659fc69` |
| `data/silver/equipments/year_2023/month_2/equipments_2023-02-01_2023-02-08.parquet` | 0 | `9a3e4e3bf0a67800749f1db4429adacb2f310799ccd945dfb5aed62e0aba7c13` |
| `data/silver/equipments/year_2023/month_2/equipments_2023-02-09_2023-02-16.parquet` | 0 | `9a3e4e3bf0a67800749f1db4429adacb2f310799ccd945dfb5aed62e0aba7c13` |
| `data/silver/equipments/year_2023/month_2/equipments_2023-02-17_2023-02-24.parquet` | 0 | `9a3e4e3bf0a67800749f1db4429adacb2f310799ccd945dfb5aed62e0aba7c13` |
| `data/silver/equipments/year_2023/month_2/equipments_2023-02-25_2023-02-28.parquet` | 0 | `9a3e4e3bf0a67800749f1db4429adacb2f310799ccd945dfb5aed62e0aba7c13` |
| `data/silver/equipments/year_2023/month_3/equipments_2023-03-01_2023-03-08.parquet` | 111 | `4660e0e8003ecaaa0d0c37887947949047d18111c331b798ea40c0612dd0d797` |
| `data/silver/equipments/year_2023/month_3/equipments_2023-03-09_2023-03-16.parquet` | 62 | `e836fd8018e35a3b6f6d5191186efa604ef2d57171ada6d169e3729c8b8f2374` |
| `data/silver/equipments/year_2023/month_3/equipments_2023-03-17_2023-03-24.parquet` | 409 | `8621f1e5cb4858908ecca650bbcc396aa714be4cfaca55031eb59b1953a23138` |
| `data/silver/equipments/year_2023/month_3/equipments_2023-03-25_2023-03-31.parquet` | 272 | `ac3a2bb8161a938e060abca187b6b443108348ea457ac233f4694876d516fcfb` |
| `data/silver/equipments/year_2023/month_4/equipments_2023-04-01_2023-04-08.parquet` | 967 | `6dfd50ba357b8b2e4b75499538a90d649639f2291a4a63c55e6ce1d186a04424` |
| `data/silver/equipments/year_2023/month_4/equipments_2023-04-09_2023-04-16.parquet` | 918 | `b04ff0e8534dbb20fbfdd6522b7af552f1fe3018815e02deea2d169e0ed57eed` |
| `data/silver/equipments/year_2023/month_4/equipments_2023-04-17_2023-04-24.parquet` | 267 | `7c9af53345afbef0f38d07f0ad81e0883e00b381c5ff94aa41e874cc1e659597` |
| `data/silver/equipments/year_2023/month_4/equipments_2023-04-25_2023-04-30.parquet` | 1341 | `a68a08a25264a739be0741365b525fc0f814ae198050f2a1d0dde5f608f6cae8` |
| `data/silver/equipments/year_2023/month_5/equipments_2023-05-01_2023-05-08.parquet` | 1058 | `a3f0cc4fdc4773296849652e6510dabe715b0dbcff7eca0e616864b078797c9c` |
| `data/silver/equipments/year_2023/month_5/equipments_2023-05-09_2023-05-16.parquet` | 2095 | `57c0c0d54829a18397b3501ffc662fe9e943156b758b4da37c9891a2ee761773` |
| `data/silver/equipments/year_2023/month_5/equipments_2023-05-17_2023-05-24.parquet` | 1544 | `60611e6495e8e93b927771191ce4cd8ad43cc3744efae36629aa517468223cf4` |
| `data/silver/equipments/year_2023/month_5/equipments_2023-05-25_2023-05-31.parquet` | 1694 | `61cbb67ad53a246343931764489301b7c05e768af99f40ca9345b0e0daf1e4dd` |
| `data/silver/equipments/year_2023/month_6/equipments_2023-06-01_2023-06-08.parquet` | 4261 | `24945408bba3377766313c0148631675cbf87eb47e03331a045bc995f20396c8` |
| `data/silver/equipments/year_2023/month_6/equipments_2023-06-09_2023-06-16.parquet` | 3124 | `98487ba16bfa533c05d9e64d7043063f8ec937297afd6368531632ede4cb66bf` |
| `data/silver/equipments/year_2023/month_6/equipments_2023-06-17_2023-06-24.parquet` | 3199 | `f5bf312cf89e9c7695914396af582f84c65628b160f1cd92603a74618feedb4d` |
| `data/silver/equipments/year_2023/month_6/equipments_2023-06-25_2023-06-30.parquet` | 3639 | `a5e3d76ea59ecfb7df3322c76e1f79d9bd6838d462c3f0f4bf26a51faf423a08` |
| `data/silver/equipments/year_2023/month_7/equipments_2023-07-01_2023-07-08.parquet` | 3449 | `7c0e4a4c59bc1bc42cd3a536737ab90582ca1f6282a86da8f8c997e63f04a763` |
| `data/silver/equipments/year_2023/month_7/equipments_2023-07-09_2023-07-16.parquet` | 4436 | `29e3665d91961f6733196cc09c44023ab7fe9990a27c79f8abce802fd7e9d87c` |
| `data/silver/equipments/year_2023/month_7/equipments_2023-07-17_2023-07-24.parquet` | 6048 | `f2bd0d09e75f7fb830f49b453fbf949549257ff9cf3f6cfa302598a8f38aff40` |
| `data/silver/equipments/year_2023/month_7/equipments_2023-07-25_2023-07-31.parquet` | 4769 | `097c02d77db76d5c77c5e8315cc050daf783ba61e1765878e483452dacc041ce` |
| `data/silver/equipments/year_2023/month_8/equipments_2023-08-01_2023-08-08.parquet` | 5340 | `53b67b169600951b1639c322096fb2edd072c23c25b41f01c5092d082083b665` |
| `data/silver/equipments/year_2023/month_8/equipments_2023-08-09_2023-08-16.parquet` | 7588 | `ea8e5f12e586a75863c7c3027ee28a6cde5bea3e1f4010d7bc96ad8d5371ce0f` |
| `data/silver/equipments/year_2023/month_8/equipments_2023-08-17_2023-08-24.parquet` | 6855 | `bc260eb317fa82a6ba0eacf8ff34b4561e1708942da5a66d7867d436aae002e8` |
| `data/silver/equipments/year_2023/month_8/equipments_2023-08-25_2023-08-31.parquet` | 7318 | `1968dfba0834ad3d61f080acff0ddcbca81d97b0e9289f26215f161d8ec57d48` |
| `data/silver/equipments/year_2023/month_9/equipments_2023-09-01_2023-09-08.parquet` | 2796 | `5cd3ee5ec6874ab44465031a40a39ea48637a2ce93986c96e5ce76c9a51e6d38` |
| `data/silver/equipments/year_2023/month_9/equipments_2023-09-09_2023-09-16.parquet` | 6035 | `182f4004625103c5c925ce050c4c6ecd828f6724fe32b90afc981db5b091da5b` |
| `data/silver/equipments/year_2023/month_9/equipments_2023-09-17_2023-09-24.parquet` | 8907 | `351037d7c70c9b9bb479b683cecbadc6d02ece214a6c0c584b2c8d68a8ec6822` |
| `data/silver/equipments/year_2023/month_9/equipments_2023-09-25_2023-09-30.parquet` | 5096 | `f7ba112efe8a38121909d88e17b07448d154cd55e0906f545c800b9510f1e7c0` |
| `data/silver/equipments/year_2024/month_1/equipments_2024-01-01_2024-01-08.parquet` | 6006 | `01365d8453eb5180d654268d4359714d038e4780cf042553b061cb70da34e28e` |
| `data/silver/equipments/year_2024/month_1/equipments_2024-01-09_2024-01-16.parquet` | 6610 | `b1e9556fd35bc7c58dc19d55f9880104ce68087271cd406610144d8160d20c00` |
| `data/silver/equipments/year_2024/month_1/equipments_2024-01-17_2024-01-24.parquet` | 7678 | `930043813f2f64da78c7e9a113d510aa98fc2d7d3cd18816b77144c3b456388b` |
| `data/silver/equipments/year_2024/month_1/equipments_2024-01-25_2024-01-31.parquet` | 9136 | `0d35d467b6d526cef464efa3c444a5377d4072f2e102e6f4edfad38b7d6532a1` |
| `data/silver/equipments/year_2024/month_10/equipments_2024-10-01_2024-10-08.parquet` | 8510 | `8a5afb399fea7289ebdc946811dc5d2b0acf30fb1ab190d10df5487bb00d5d57` |
| `data/silver/equipments/year_2024/month_10/equipments_2024-10-09_2024-10-16.parquet` | 6939 | `e392848c8b9556940be63968d1b2906638f0583a28ec315f022c14ec3b52cfe7` |
| `data/silver/equipments/year_2024/month_10/equipments_2024-10-17_2024-10-24.parquet` | 6806 | `1ffba9173f6275cdc2fc84a00dda439ddf942a515fee98f01aac52020062153b` |
| `data/silver/equipments/year_2024/month_10/equipments_2024-10-25_2024-10-31.parquet` | 7854 | `44430d1c7a56711a04a89c3e020a4bbf7bb1d29c2cd03dc98f4a93608b87c809` |
| `data/silver/equipments/year_2024/month_11/equipments_2024-11-01_2024-11-08.parquet` | 9488 | `26400bd9ef89ebdb86639ecca4284e486c64b2ac7cd529331403019d1c1df41e` |
| `data/silver/equipments/year_2024/month_11/equipments_2024-11-09_2024-11-16.parquet` | 7353 | `dc6da184d763f9b1cdd0ee1d236709fcb682396b9f471b4559126a08e44d934a` |
| `data/silver/equipments/year_2024/month_11/equipments_2024-11-17_2024-11-24.parquet` | 7013 | `715e196f734106f6737d232fb0c6f8b31e0a6996e1962c1fde418147b0d35e1f` |
| `data/silver/equipments/year_2024/month_11/equipments_2024-11-25_2024-11-30.parquet` | 7489 | `39b793195da6cc1ec1b35a8f820a014457e1dc0a91b4910c36134d433bfa341c` |
| `data/silver/equipments/year_2024/month_12/equipments_2024-12-01_2024-12-08.parquet` | 6588 | `39a07de1d0cc1b55b139dab21913f9fbfe0d48bb366584651a9db29c6b336b53` |
| `data/silver/equipments/year_2024/month_12/equipments_2024-12-09_2024-12-16.parquet` | 9741 | `576691344a6886256b8f608e8d49a037c885e8f7fba76577ac969d378b577ea6` |
| `data/silver/equipments/year_2024/month_12/equipments_2024-12-17_2024-12-24.parquet` | 9640 | `f4a51601e865d86c0102b629ee170988cbb3aebde561e21b5136fb3ff28ae9d4` |
| `data/silver/equipments/year_2024/month_12/equipments_2024-12-25_2024-12-31.parquet` | 13862 | `129774e5037999f165d27f0edf54e8d5b0dc08241743e0e8f88e13bd928fd19f` |
| `data/silver/equipments/year_2024/month_2/equipments_2024-02-01_2024-02-08.parquet` | 11831 | `dcc8c29941837976437c6131957c8de991eb8af6600b7288c73d98feb2ecc501` |
| `data/silver/equipments/year_2024/month_2/equipments_2024-02-09_2024-02-16.parquet` | 1550 | `821f390bdacfe57224c949031b5571caced664798dd80e068822b1d44ef2d089` |
| `data/silver/equipments/year_2024/month_2/equipments_2024-02-17_2024-02-24.parquet` | 4728 | `f32f268074a9102dfcac54e2943d3ae373eb97aeb34e7a60155220ca7a2e7160` |
| `data/silver/equipments/year_2024/month_2/equipments_2024-02-25_2024-02-29.parquet` | 4467 | `098f1e8b46afe97837600512854445de647b2e33e0c3cf26ad92e74ae9106db4` |
| `data/silver/equipments/year_2024/month_3/equipments_2024-03-01_2024-03-08.parquet` | 6486 | `4d0aad257cbe3017b45b0a7fe168e49cdeaebc8b0495a9dc54efaceab7ad719e` |
| `data/silver/equipments/year_2024/month_3/equipments_2024-03-09_2024-03-16.parquet` | 5535 | `79e8b02a358a7eb65983342d31da26de30f2d82c060bdb72b49b36a09d853cb3` |
| `data/silver/equipments/year_2024/month_3/equipments_2024-03-17_2024-03-24.parquet` | 6096 | `a7de2a5c83cb5fb1c88fa5d73f3a905812b5efd61a80e4021ca5d694c04f84f8` |
| `data/silver/equipments/year_2024/month_3/equipments_2024-03-25_2024-03-31.parquet` | 6488 | `21f499c5fc82f326ab2d3a12d4ae438fa1e35952dd4623d5d26e1b634725353a` |
| `data/silver/equipments/year_2024/month_4/equipments_2024-04-01_2024-04-08.parquet` | 5526 | `b86f3dbe1bfa634e3cbd4e324f1b938f572c05f0a9039face5ab044ec417043e` |
| `data/silver/equipments/year_2024/month_4/equipments_2024-04-09_2024-04-16.parquet` | 5780 | `8c002abf7af69717fdf0a45a64b2c969d6a7ac10c7ffa2cd6dd3d3182975a25b` |
| `data/silver/equipments/year_2024/month_4/equipments_2024-04-17_2024-04-24.parquet` | 7402 | `a354cf2d23b70e8a62f20da3f836ffdafe51e4c3550e9335bb695364310f59b9` |
| `data/silver/equipments/year_2024/month_4/equipments_2024-04-25_2024-04-30.parquet` | 4569 | `5891ac53687c882ad49b8998a39fa5bcbd38bf0980af12db978cc241f56ac4a6` |
| `data/silver/equipments/year_2024/month_5/equipments_2024-05-01_2024-05-08.parquet` | 4518 | `16015313e890277fdcb9a7c90f57217c5025e39a083c0b5e0a0a512f135112a9` |
| `data/silver/equipments/year_2024/month_5/equipments_2024-05-09_2024-05-16.parquet` | 5417 | `4a3da8423fa6e1ec5703d9b58a0068f3aa01f00fdba235ebbaf0b3de590aec59` |
| `data/silver/equipments/year_2024/month_5/equipments_2024-05-17_2024-05-24.parquet` | 4284 | `a85d37b7a7bb2b3aa10e30e14d4c4ebda39e685ec94573c2094240821461a9dd` |
| `data/silver/equipments/year_2024/month_5/equipments_2024-05-25_2024-05-31.parquet` | 4079 | `17c47651911fe3974a35f49c169f54ffbd210f069a62386c0b88a16ad34c8c74` |
| `data/silver/equipments/year_2024/month_6/equipments_2024-06-01_2024-06-08.parquet` | 3652 | `1d7d7c0fe3002dc48e46982cb76e8406abfa0e6f195f5c14fcb0e4bccc7b621a` |
| `data/silver/equipments/year_2024/month_6/equipments_2024-06-09_2024-06-16.parquet` | 4548 | `1c47e68b254b5b61021741cbbbbd8be7200daa484cf366e1f8e71138f210cbb6` |
| `data/silver/equipments/year_2024/month_6/equipments_2024-06-17_2024-06-24.parquet` | 4709 | `30ca10faad726733d6cf46223e1a6cd0e5c614ce9c1f3e8f981fa0d4eb3122a9` |
| `data/silver/equipments/year_2024/month_6/equipments_2024-06-25_2024-06-30.parquet` | 1799 | `295e56b5d863ad1e1d88738dd505cf953342138a269a8046e740f5cf9af03f4d` |
| `data/silver/equipments/year_2024/month_7/equipments_2024-07-01_2024-07-08.parquet` | 4782 | `3e6c059428b178e229c14f7bdb92f434feb1fa96b5faefb448f186d0d271f047` |
| `data/silver/equipments/year_2024/month_7/equipments_2024-07-09_2024-07-16.parquet` | 2901 | `b1a117a738edcb8c1d714962c57dd5d343f0170e59c616db1779895a808f43e9` |
| `data/silver/equipments/year_2024/month_7/equipments_2024-07-17_2024-07-24.parquet` | 4240 | `71765d2205591be1b6b3be13029d68f2a50d131b35dc75d8a516690020668e61` |
| `data/silver/equipments/year_2024/month_7/equipments_2024-07-25_2024-07-31.parquet` | 3030 | `6cf2ca09b1462acff238a695696d4a2925787ce43596901e2e94d6bdd5c329f0` |
| `data/silver/equipments/year_2024/month_8/equipments_2024-08-01_2024-08-08.parquet` | 5493 | `32e34c3bc025a29982df164e5babbdb4d5615e52f00b81c7831a13868457e48c` |
| `data/silver/equipments/year_2024/month_8/equipments_2024-08-09_2024-08-16.parquet` | 5793 | `6b29d0f7c260b3fc2362d58f1c49a4d2678cc653085fc5384b11a0bd36df89ea` |
| `data/silver/equipments/year_2024/month_8/equipments_2024-08-17_2024-08-24.parquet` | 9078 | `e28ea6c649f4aec11e37050207391de915a879609255671f30fb304f4b0ed7e0` |
| `data/silver/equipments/year_2024/month_8/equipments_2024-08-25_2024-08-31.parquet` | 4480 | `d90f5048ca4c57009ef109bd0813bdfd43a9e0e30ab4430d75cc8492bf079099` |
| `data/silver/equipments/year_2024/month_9/equipments_2024-09-01_2024-09-08.parquet` | 2800 | `61ad15346ce7f8f410f3589d73e679e1efa6020a4b3eb87c1fd63efdced9be92` |
| `data/silver/equipments/year_2024/month_9/equipments_2024-09-09_2024-09-16.parquet` | 7087 | `d9a8cc0a788b836f334c5575f8f4226044bd24eb3e8b3e1a61debcc177e70dbe` |
| `data/silver/equipments/year_2024/month_9/equipments_2024-09-17_2024-09-24.parquet` | 7443 | `953ecda5439d96b3537f595479ca0271d718240a02deca6e6cfff6bb6fb2db3b` |
| `data/silver/equipments/year_2024/month_9/equipments_2024-09-25_2024-09-30.parquet` | 4911 | `b5291a0f7a324dbc66648588c7125b6ce7693257e5e9132c75fc84ab27792fe0` |
| `data/silver/equipments/year_2025/month_1/equipments_2025-01-01_2025-01-08.parquet` | 7379 | `f91a84682c0d59edcf347c398eced2ca5832da4d5299b8241633a74b9ca74478` |
| `data/silver/equipments/year_2025/month_1/equipments_2025-01-09_2025-01-16.parquet` | 7942 | `b2bc3c7d7f26a5de6a45925564aeba428f3e39686dc389f043a7d331fcebc6cc` |
| `data/silver/equipments/year_2025/month_1/equipments_2025-01-17_2025-01-24.parquet` | 12881 | `a48325f98a028cc45a5ff5a5e0ed0367c1aee88bc520fcad237ebb3aef8f7bc6` |
| `data/silver/equipments/year_2025/month_1/equipments_2025-01-25_2025-01-31.parquet` | 813 | `7616e82e80506f701504860e1bef1ef9268e794319ac8e778884bf9b6fcabd75` |
| `data/silver/equipments/year_2025/month_10/equipments_2025-10-01_2025-10-08.parquet` | 3288 | `39f4b239876e150061aebc1953be96fa7b7bd0e57477d0425425d94b8689c3b6` |
| `data/silver/equipments/year_2025/month_10/equipments_2025-10-09_2025-10-16.parquet` | 3692 | `351e0c694b583ad72976bc02028aec84fa5f5f1c6aa9c0383a073360325961e5` |
| `data/silver/equipments/year_2025/month_10/equipments_2025-10-17_2025-10-24.parquet` | 5401 | `664024567867c9152443403916cc201065155b62880127c382dbe2aa9c1dccf0` |
| `data/silver/equipments/year_2025/month_10/equipments_2025-10-25_2025-10-31.parquet` | 4881 | `2206dfcc6820588c92eca11ef74f4cd57787ba797b4293dbffd587307757d340` |
| `data/silver/equipments/year_2025/month_11/equipments_2025-11-01_2025-11-08.parquet` | 4140 | `536ffbfd981ae16a9f747e94675fb97fee70bc88c5e4834f4c04dda8c2a8025d` |
| `data/silver/equipments/year_2025/month_11/equipments_2025-11-09_2025-11-16.parquet` | 4967 | `4b74a85e49cc1e13afe4b41c2ee06d5298c7cf6ab18a97eeeab3f8220283731e` |
| `data/silver/equipments/year_2025/month_11/equipments_2025-11-17_2025-11-24.parquet` | 6576 | `f3c129dccc70fe55e926be355a0b73379d8fe3497d51f6b60c20e051f572f95d` |
| `data/silver/equipments/year_2025/month_11/equipments_2025-11-25_2025-11-30.parquet` | 3999 | `5e2b455e858fffa9b9282f59651581adbb544edec69dcb0f9952e22b3b823b9e` |
| `data/silver/equipments/year_2025/month_12/equipments_2025-12-01_2025-12-08.parquet` | 5067 | `50cc2c2498b24ea937c1357406b5c969f9ad36775ee7b781bf0593b610815fec` |
| `data/silver/equipments/year_2025/month_12/equipments_2025-12-09_2025-12-16.parquet` | 6350 | `ba3dcd2fdfffb43e453a9fd885b19d8a1fe6ca135f1667c57c4ffaa176d61dfa` |
| `data/silver/equipments/year_2025/month_12/equipments_2025-12-17_2025-12-24.parquet` | 7452 | `87199d3e50370a8c140e4a17d06e60ebe2753838e9b707bc2c392f043ebb4fd1` |
| `data/silver/equipments/year_2025/month_12/equipments_2025-12-25_2025-12-31.parquet` | 12125 | `7d60bb368ce38f721e8c1d560eac7594ec43049047eb35747bf164ef462b673c` |
| `data/silver/equipments/year_2025/month_2/equipments_2025-02-01_2025-02-08.parquet` | 3752 | `287a09496861c33278c4525da8b81964c52221713bf36e00214216b9eee44fba` |
| `data/silver/equipments/year_2025/month_2/equipments_2025-02-09_2025-02-16.parquet` | 8817 | `cdeacc3c1731718407399f9bbeeba1f1a7f1f20774c7fba959ff2308ee16bec8` |
| `data/silver/equipments/year_2025/month_2/equipments_2025-02-17_2025-02-24.parquet` | 8234 | `f9938db2fc2f4d64c63263c83a856b916c42476f8f4b6cd690a739d1193864a4` |
| `data/silver/equipments/year_2025/month_2/equipments_2025-02-25_2025-02-28.parquet` | 6792 | `8b7ca0219e87f79bb27c71e5b65e2489dbb5cfff4cc8810e82dd2db2b238ab82` |
| `data/silver/equipments/year_2025/month_3/equipments_2025-03-01_2025-03-08.parquet` | 6665 | `35fd7946d3157516837a2fbd97f1fb3d987141112d0fad172c113b4b4f0dc4a3` |
| `data/silver/equipments/year_2025/month_3/equipments_2025-03-09_2025-03-16.parquet` | 5685 | `3300f6c56ae7f9629d813982ac0447c97f77d95aa034ff8cab586410e5bec153` |
| `data/silver/equipments/year_2025/month_3/equipments_2025-03-17_2025-03-24.parquet` | 10254 | `c72a36122473dc6547c30c99cfdcdd75159aa227198d1bce4d979f51b44b05ff` |
| `data/silver/equipments/year_2025/month_3/equipments_2025-03-25_2025-03-31.parquet` | 7752 | `14bf7abe88fe9a4e8da1a2e6aefe01c6081c4ca20e089162abda2f50ae262b04` |
| `data/silver/equipments/year_2025/month_4/equipments_2025-04-01_2025-04-08.parquet` | 6645 | `277515009b6ca3a5d1514a780c70cee21a3dc4bf3dc3a1981a6757bf09c37703` |
| `data/silver/equipments/year_2025/month_4/equipments_2025-04-09_2025-04-16.parquet` | 9329 | `25906dd0261713ec5bb1738e0f85339555789f9bf33412cf184a8aba8fa8156d` |
| `data/silver/equipments/year_2025/month_4/equipments_2025-04-17_2025-04-24.parquet` | 6008 | `84fdb7a714e28f11ced00bbc423a15f8a046c9b04b68c9944c424aaebe248a41` |
| `data/silver/equipments/year_2025/month_4/equipments_2025-04-25_2025-04-30.parquet` | 5801 | `9e80bd52b10a676ef960e41c853745689b75a3d4917320f886880fa16f706e85` |
| `data/silver/equipments/year_2025/month_5/equipments_2025-05-01_2025-05-08.parquet` | 5613 | `88526eb7dfdb9afabf2bcbc97ecdb40dc75141a1112b6f77a7cb7fd28b234a63` |
| `data/silver/equipments/year_2025/month_5/equipments_2025-05-09_2025-05-16.parquet` | 8483 | `ffdffecb8c672451afcf77444defbc3a2e892bfaf73c4ce6ed11f4584148b408` |
| `data/silver/equipments/year_2025/month_5/equipments_2025-05-17_2025-05-24.parquet` | 8888 | `2217a8e61eb762fc5dec1331b64a40ed9707ef4dcfe51479f13ca3735ef8e34c` |
| `data/silver/equipments/year_2025/month_5/equipments_2025-05-25_2025-05-31.parquet` | 6568 | `bbccdb22cb1f0322b1245e451961506511230cd4b35ea212076468613d7650dd` |
| `data/silver/equipments/year_2025/month_6/equipments_2025-06-01_2025-06-08.parquet` | 4137 | `ef8c25852b1f41fa9c83635d7907e981a9d729e108527ab43877c231e23d32b5` |
| `data/silver/equipments/year_2025/month_6/equipments_2025-06-09_2025-06-16.parquet` | 8212 | `f0408aa2cab3beb26cca1d06b54186ed605a7c428c457127a21a9fe109174dcd` |
| `data/silver/equipments/year_2025/month_6/equipments_2025-06-17_2025-06-24.parquet` | 9559 | `a1f2422f72f5d32cfc26b3c716af4e8a206a9b1b0faa8e46e13e5e69491e418f` |
| `data/silver/equipments/year_2025/month_6/equipments_2025-06-25_2025-06-30.parquet` | 9449 | `c303ab88e898937ffb442953090687949670a31609e029ce7e65bb3758a6be5f` |
| `data/silver/equipments/year_2025/month_7/equipments_2025-07-01_2025-07-08.parquet` | 7360 | `b13f9e27a3c020dc6c7a9133035196cbcef39869d96fbd1b5c671f721f13e9d0` |
| `data/silver/equipments/year_2025/month_7/equipments_2025-07-09_2025-07-16.parquet` | 5708 | `c0db7a95fd789ee6e649d5e0d02652661f2f06700882880e0e41e2eaf8e4a284` |
| `data/silver/equipments/year_2025/month_7/equipments_2025-07-17_2025-07-24.parquet` | 6232 | `1b47f07fea1e1f73e57f9c583c39989bd5ef6ade19794a018867099aba1f8e89` |
| `data/silver/equipments/year_2025/month_7/equipments_2025-07-25_2025-07-31.parquet` | 6699 | `3d9dbb706d48122d158d066254fe7a35cb9ccfa90ba1300be44e9dde9e8486e3` |
| `data/silver/equipments/year_2025/month_8/equipments_2025-08-01_2025-08-08.parquet` | 6383 | `751c19f7e010752bf56cb0ab75f4f06e69fd6474f900511ad76b481e3cfa00a9` |
| `data/silver/equipments/year_2025/month_8/equipments_2025-08-09_2025-08-16.parquet` | 5073 | `ed3f1653fa11fb71340750aaf5cad5a6d52022c3fd2b4a6ade47a3a281d0cf1c` |
| `data/silver/equipments/year_2025/month_8/equipments_2025-08-17_2025-08-24.parquet` | 8007 | `14e3bca6cff9004c6d3d59486d92334778ee9db387f06c4992ed3f57ca241495` |
| `data/silver/equipments/year_2025/month_8/equipments_2025-08-25_2025-08-31.parquet` | 3391 | `a005042c4b48585a1d199acda6eaf82c7e95617d55068a7f3bd04d649470fbfe` |
| `data/silver/equipments/year_2025/month_9/equipments_2025-09-01_2025-09-08.parquet` | 2586 | `585e13264d0be1a81328ab14cfc7f2147d3db0dea9464954e9ce7a6fcd599c53` |
| `data/silver/equipments/year_2025/month_9/equipments_2025-09-09_2025-09-16.parquet` | 4985 | `954ea4912313480546dd69973b187b096d2a430916b2da37227e696cf3f5d0ed` |
| `data/silver/equipments/year_2025/month_9/equipments_2025-09-17_2025-09-24.parquet` | 4176 | `02f3fa4b2dc3ff32f911d531802d168487617a38dd639b1ba30eb2f39a3a400e` |
| `data/silver/equipments/year_2025/month_9/equipments_2025-09-25_2025-09-30.parquet` | 4328 | `c6630dca7b62166622f9efa3a9fea33f6913a64c02656236f47efcd09b45b1e3` |
| `data/silver/equipments/year_2026/month_1/equipments_2026-01-01_2026-01-08.parquet` | 3748 | `74c0311c6064182ce579dc87d379818c2a03de39f39f23ae008ed9555b9e8987` |
| `data/silver/equipments/year_2026/month_1/equipments_2026-01-09_2026-01-16.parquet` | 8295 | `c6ed97282fd9a26f02e0c92c7438d5be3e391a09db42f5d08f7b6cfb080fb1ea` |
| `data/silver/equipments/year_2026/month_1/equipments_2026-01-17_2026-01-24.parquet` | 6370 | `59a1ce2af53428d347f59ca41229935d2f06836a5ffdd47f920b43dfd27c0ffc` |
| `data/silver/equipments/year_2026/month_1/equipments_2026-01-25_2026-01-31.parquet` | 5860 | `aaa10143200cb23d91ed18421d1da25d3dbdf664e6c471236c693f74a38c7e50` |
| `data/silver/equipments/year_2026/month_10/equipments_2026-10-01_2026-10-08.parquet` | 8336 | `879b671a0c35289a9f0ab93142dfedece2f91eb10d7fa8d1035379be929049b1` |
| `data/silver/equipments/year_2026/month_10/equipments_2026-10-09_2026-10-16.parquet` | 6895 | `6060eb5fef4d922d89f35dbf2f0b7930c1e4905b9904103b523aae2c0dbf81c5` |
| `data/silver/equipments/year_2026/month_10/equipments_2026-10-17_2026-10-24.parquet` | 5436 | `1d8b432035cf26347fa18b66b7b1591033fd4479bb04622124bd1dcb7e7716d3` |
| `data/silver/equipments/year_2026/month_10/equipments_2026-10-25_2026-10-31.parquet` | 2254 | `d684db06b62397383aad66ed435166964de9fd93f95fd880d0a0ef0de61e00be` |
| `data/silver/equipments/year_2026/month_11/equipments_2026-11-01_2026-11-08.parquet` | 6628 | `c01a33d2d0c97a2482b99d6c2e1d5d52e7f5b0463d738057db7ae22968e592bf` |
| `data/silver/equipments/year_2026/month_11/equipments_2026-11-09_2026-11-16.parquet` | 6784 | `9462d28340ce721932d0a511caa8f3a5d4db97b02ec2987bbee23ea3ee6838e5` |
| `data/silver/equipments/year_2026/month_11/equipments_2026-11-17_2026-11-24.parquet` | 7838 | `a27385acdbfd9ace2841f4e86b38e708dae6ad99939d1b59f711d7119db115d2` |
| `data/silver/equipments/year_2026/month_11/equipments_2026-11-25_2026-11-30.parquet` | 3466 | `7c65ddf694802e5f8267ce00f2ca19f7c2f57a3b64f2d6186fc1d796f203ffa3` |
| `data/silver/equipments/year_2026/month_12/equipments_2026-12-01_2026-12-08.parquet` | 4554 | `ca2a13c0b32cf334fb092cf796e34d153d99f3749a6f9c9ecd244c7f52ef9e7b` |
| `data/silver/equipments/year_2026/month_12/equipments_2026-12-09_2026-12-16.parquet` | 2948 | `cdc026ad2e0d6718b0330bd74a13bad4967694d408a29a8a0a22456bdd9c1329` |
| `data/silver/equipments/year_2026/month_2/equipments_2026-02-01_2026-02-08.parquet` | 6238 | `d540a77371c04d948bd5ddda6c939879b00b6f9384af420cde2a0a80dcfca96b` |
| `data/silver/equipments/year_2026/month_2/equipments_2026-02-09_2026-02-16.parquet` | 6827 | `c4d9ce5d51e2e0b32df543c6147239f77ffc069a55550c701474e45628f480d8` |
| `data/silver/equipments/year_2026/month_2/equipments_2026-02-17_2026-02-24.parquet` | 606 | `97187c3f56d3634d17801bad59bf9d0f3998bcfa933986552b95023219db1d61` |
| `data/silver/equipments/year_2026/month_2/equipments_2026-02-25_2026-02-28.parquet` | 1682 | `90a498cf0e2ec0af91411f3aa55314d2ecb8c33ec03dd79e9587eafb873f4683` |
| `data/silver/equipments/year_2026/month_3/equipments_2026-03-01_2026-03-08.parquet` | 4818 | `79e11560531d0f8808e60502bb79ca19187af975c8641bce837ed9aa88d1a435` |
| `data/silver/equipments/year_2026/month_3/equipments_2026-03-09_2026-03-16.parquet` | 5998 | `300113ca6d4f26e5c6b882f0cac4cfcc20f1017f97c2b80e53d1f9e3d063a47e` |
| `data/silver/equipments/year_2026/month_3/equipments_2026-03-17_2026-03-24.parquet` | 7867 | `4b3a524ee6e40d3dcf5a96c82fee54557f6a02fcfe160cf5d19e197457db42dd` |
| `data/silver/equipments/year_2026/month_3/equipments_2026-03-25_2026-03-31.parquet` | 6728 | `bcd5db8871c8fa05b5ba2867589103a9f25484b8e7d06c833d132fb09d9c0cc3` |
| `data/silver/equipments/year_2026/month_4/equipments_2026-04-01_2026-04-08.parquet` | 6565 | `ac79a1fd33cafbe000bf5e9185bf2ae7de41b13cacfb02842550a5706e313de1` |
| `data/silver/equipments/year_2026/month_4/equipments_2026-04-09_2026-04-16.parquet` | 6580 | `4be4a411ac7b5c2d1900142a6116ed8de5ccb956f04e451d41ebb6afacca147c` |
| `data/silver/equipments/year_2026/month_4/equipments_2026-04-17_2026-04-24.parquet` | 8767 | `10d561b86abde8770ce3cf8e4ac9829c2c436166c3675c054db8ccd5ed53159e` |
| `data/silver/equipments/year_2026/month_4/equipments_2026-04-25_2026-04-30.parquet` | 2431 | `870d38625dd127a80c0a9cfd349b3af4aa2f2c8006671d521b7191ca3049aec1` |
| `data/silver/equipments/year_2026/month_5/equipments_2026-05-01_2026-05-08.parquet` | 4630 | `446f3418874979570fa0963f23b07983220688629be4dbe696dcbdc2e49e16ee` |
| `data/silver/equipments/year_2026/month_5/equipments_2026-05-09_2026-05-16.parquet` | 5012 | `2576bac22db29bc2d81e5ff2b62d61bd41d0aef0ee4db0733a2942088719be08` |
| `data/silver/equipments/year_2026/month_5/equipments_2026-05-17_2026-05-24.parquet` | 5608 | `50ff43896e9e232a86c2a502261803ca0195cbb9a36d8b68423449f3c80350f9` |
| `data/silver/equipments/year_2026/month_5/equipments_2026-05-25_2026-05-31.parquet` | 7005 | `140925b824f5a33b7f6dc6135f7b3666257730cb9e6c1f896832ea5e41bcc9d3` |
| `data/silver/equipments/year_2026/month_6/equipments_2026-06-01_2026-06-08.parquet` | 7221 | `c5b9acefe91d4df1190eaaa86704465c9110a6db861d85fc53b0d537a83c418b` |
| `data/silver/equipments/year_2026/month_6/equipments_2026-06-09_2026-06-16.parquet` | 7063 | `cef7c5ece9107ac02ae5c30738b5c532324911468bc934c075ec8b7b908326ae` |
| `data/silver/equipments/year_2026/month_6/equipments_2026-06-17_2026-06-24.parquet` | 5922 | `c9f1e69be19cc4cce1e4656dc01605195640e57272f3daf8f0800a2471636596` |
| `data/silver/equipments/year_2026/month_6/equipments_2026-06-25_2026-06-30.parquet` | 4032 | `621f84f68cdbaeab68dd6f8d1e69fd08e9a581542405865ab877e5edad8cc98f` |
| `data/silver/equipments/year_2026/month_7/equipments_2026-07-01_2026-07-08.parquet` | 6337 | `579fa59a34b2c6ec33900677b17d7a85a3e246cde9c960151bea325a7936845a` |
| `data/silver/equipments/year_2026/month_7/equipments_2026-07-09_2026-07-16.parquet` | 5740 | `5fa04f2a1acf4109a326dd8bb0582d0f319b1049320a990ec28bc116d0782af2` |
| `data/silver/equipments/year_2026/month_7/equipments_2026-07-17_2026-07-24.parquet` | 6318 | `2b991b89b03257f71d28ac0a9c7e1ccab9fbb8e9baa9f586f65cf085fbbfd392` |
| `data/silver/equipments/year_2026/month_7/equipments_2026-07-25_2026-07-31.parquet` | 7591 | `640fec166ac61211f9d1ea56ce1f68127292f03cf2c1b7be0f8c5ece578b324c` |
| `data/silver/equipments/year_2026/month_8/equipments_2026-08-01_2026-08-08.parquet` | 5524 | `09168179f6b0ef265e2e0c7f71f5e5ab8d7322eb8154e136edf73da58df37314` |
| `data/silver/equipments/year_2026/month_8/equipments_2026-08-09_2026-08-16.parquet` | 4443 | `1e25b9d3417f151d03320f052eac3a577d2c01ff602c457977fa785ac88f892b` |
| `data/silver/equipments/year_2026/month_8/equipments_2026-08-17_2026-08-24.parquet` | 5594 | `1648654329dc35eff1c89ae51453ded1db81730a797874a28bb4a78d6300db20` |
| `data/silver/equipments/year_2026/month_8/equipments_2026-08-25_2026-08-31.parquet` | 6199 | `d50381ecb972a652de0116e03c9c145215a4201cdb3df974a74a299a36ccd311` |
| `data/silver/equipments/year_2026/month_9/equipments_2026-09-01_2026-09-08.parquet` | 2897 | `95eef32583bf74bc257e25e08b07535b0db9122928a11a95d77bcc0f2caf8308` |
| `data/silver/equipments/year_2026/month_9/equipments_2026-09-09_2026-09-16.parquet` | 8129 | `2ae7f42d7b534d0e3b617fa7f8e368cd68a64e8cd557f43fe42df69633cbce1b` |
| `data/silver/equipments/year_2026/month_9/equipments_2026-09-17_2026-09-24.parquet` | 6758 | `c4308d29f55e901699036f9b3956c6dd8f6b2506c0c6432ec5b6f0a7f806bfeb` |
| `data/silver/equipments/year_2026/month_9/equipments_2026-09-25_2026-09-30.parquet` | 3977 | `5e494bc6b3b3af053695d5c4135ae9226cf1a233843016a6d08195dc059c8785` |

Số tệp Parquet: 190; tổng số dòng: 1041138

Dữ liệu Bronze (`data/bronze/`) không được băm vì dung lượng; thư mục `data/` không nằm trong kho.

## 5. Sao lưu Gold

`pg_dump` hai schema `gold` và `etl` của cơ sở `egp_gold` (PostgreSQL 18.6, định dạng custom `-Fc`) ra `data/backup/gold_20261213.dump`. Tệp không commit (nằm trong `data/`).

Dump: `data/backup/gold_20261213.dump` 77916362 byte, SHA-256 `519036ff7f4446b8dce9d347af77ea0749e0287546aee7a6384361d94efa769e`

SHA-256 chỉ xác nhận tệp sao chép đúng nguyên vẹn: hai lần `pg_dump` cùng một cơ sở cho hai tệp có mã băm khác nhau.

Lệnh tạo (PowerShell; thay `<user>`; dùng `-f` thì `pg_dump` Windows không mở được đường dẫn có chữ như "Đ" trong tên thư mục, nên chuyển hướng đầu ra):

```powershell
cmd /c '"C:\Program Files\PostgreSQL\18\bin\pg_dump.exe" -h localhost -U <user> -d egp_gold -n gold -n etl -Fc > data\backup\gold_20261213.dump'
```

Khôi phục vào một cơ sở mới để kiểm (không đụng Gold đang dùng):

```powershell
& 'C:\Program Files\PostgreSQL\18\bin\createdb.exe' -h localhost -U <user> egp_gold_khoiphuc
cmd /c '"C:\Program Files\PostgreSQL\18\bin\pg_restore.exe" -h localhost -U <user> -d egp_gold_khoiphuc --no-owner < data\backup\gold_20261213.dump'
```

Khôi phục đè lên `egp_gold` (mất Gold hiện tại): thêm `--clean --if-exists` và đổi `-d egp_gold`. **Đã thử khôi phục thật ngày 19/12/2026** bằng `scripts/kiem_khoi_phuc_dump.py` (chủ dự án tạo trước cơ sở trống `egp_gold_kiem` vì tài khoản dự án không có quyền CREATEDB; script chỉ đọc Gold thật, khôi phục qua stdin, đếm số dòng, rồi xóa cơ sở tạm). `pg_restore` thoát mã 0 sau 23 giây, 11/11 bảng của `gold` và `etl` có số dòng bằng Gold thật, cơ sở tạm đã xóa (còn lại 0):

| Bảng | Gold thật | Bản khôi phục |
|---|---|---|
| `etl.etl_run_log` | 6 | 6 |
| `gold.dim_don_vi_mua` | 1.913 | 1.913 |
| `gold.dim_hang` | 20.319 | 20.319 |
| `gold.dim_loai_hang` | 173 | 173 |
| `gold.dim_nha_thau` | 2.748 | 2.748 |
| `gold.dim_nhom_hang` | 21 | 21 |
| `gold.dim_san_pham` | 214.215 | 214.215 |
| `gold.dim_thoi_gian` | 1.412 | 1.412 |
| `gold.dim_tinh` | 37 | 37 |
| `gold.dim_xuat_xu` | 78 | 78 |
| `gold.fact_trung_thau` | 1.041.138 | 1.041.138 |

Phạm vi của phép kiểm: chỉ so **số dòng** từng bảng (không so nội dung từng ô, không so view và chỉ mục); kiểm các bảng chiều và fact đã đủ để dựng lại mô hình Power BI nhưng chưa phải chứng minh giống từng dòng. Chạy lại: `.venv/Scripts/python.exe scripts/kiem_khoi_phuc_dump.py` sau khi tạo cơ sở trống `egp_gold_kiem`.

## 6. Kiểm lại

```powershell
.\.venv\Scripts\python.exe scripts\kiem_dong_bang.py
```

Tính lại mã băm và so với bản kê này: mã nguồn ở commit `HEAD` (hoặc `--ref v1.1`), các tệp Parquet Silver và tệp sao lưu nếu có trên máy. Mã thoát 0 và dòng `KHỚP bản kê đóng băng` là đạt. Máy không có `data/` (bản clone từ GitHub) vẫn kiểm được phần mã nguồn; phần Silver và sao lưu được bỏ qua và nói rõ. Cần `git` trong PATH; cần `pyarrow` khi có thư mục Silver (đọc số dòng Parquet).

Muốn dựng lại bản kê sau khi cố ý đổi gì đó: `python scripts\kiem_dong_bang.py --in-bang`.
