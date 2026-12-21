# 검색 성능 평가 결과

top_k = 5, 브랜드 제품 질문 18문항 / 조건 추천 11문항

| 설정 (임베딩 · 청크 / 메타데이터 필터) | 브랜드 질문 Hit@5 | 추천 Precision@5 | 비역사 청크 비율 |
|---|---|---|---|
| ko-sroberta · 500자 / 필터 X | 94% (17/18) | 79% | 95% |
| ko-sroberta · 500자 / 필터 O | 100% (18/18) | 98% | 92% |
| e5-small · 500자 / 필터 X | 83% (15/18) | 77% | 94% |
| e5-small · 500자 / 필터 O | 100% (18/18) | 96% | 94% |
| e5-small · 800자 / 필터 X | 83% (15/18) | 77% | 95% |
| e5-small · 800자 / 필터 O | 100% (18/18) | 96% | 93% |

## 상품 추천 (규칙 기반 순위)

기대 제품 Top-5 포함률: **92% (11/12)** · 제약 조건 위반은 tests/test_rank.py 로 0건 확인

- O 나는 20대이고 10만 원대 가죽 가방을 찾고 있어. 자전거를 타고 다녀서 내구성이 좋은 제품이면 좋겠어. → HZ_CP14, MANGO_2
- O 30만원 이하 가죽 크로스백 → HZ_CP14, VQ_TOQUE_PICCOLO, VQ_GRAB_FLOR, VQ_ATTACHE_KNOTTED
- O 30만원 이하 천연가죽 토트백 → VQ_TOQUE_PICCOLO, VQ_GRAB_FLOR, VQ_ATTACHE_KNOTTED, MANGO_2
- O 자전거 출퇴근용 백팩 추천 → HZ_R28_M, DEUTER_1, COACH_2, MANDARINA_DU_1, BARBOUR_2
- O 50~70만원 가죽 백팩, 튼튼한 거 → HZ_R28_M
- O 자전거 탈 때 메는 가죽 메신저백 → HZ_CM141_S, ASPINAL_OF_L_1
- X 50만원 이하 소가죽 크로스백 추천 → HZ_CM141_S, HZ_CP14, VQ_TOQUE_PICCOLO, VQ_GRAB_FLOR, VQ_ATTACHE_KNOTTED
- O 100만원 이상 가죽 가방 추천 → COACH_2, MULBERRY_2, RIMOWA_2, LC_LE_SMART_L, ASPINAL_OF_L_2
- O 나일론 가방 추천해줘 → DEUTER_1, MANDARINA_DU_1, DEUTER_2, LC_PLIAGE_ENERGY, MANDARINA_DU_2
- O 20만원대 가방 추천 → HZ_CP14, VQ_TOQUE_PICCOLO, VQ_GRAB_FLOR, VQ_ATTACHE_KNOTTED, MANDARINA_DU_1
- O 인조가죽도 괜찮은 30만원 이하 가죽 백팩 → LQ_CANELE_BACKPACK
- O 인조가죽도 괜찮은 30만원대 숄더백 → LQ_SOFT_ALSACE

## 의도 분류

정확도: **100% (23/23)**

- O 루이까또즈는 뭘 잘 만들어? → brand (정답 brand)
- O 롱샴 대표 가방이 뭐야? → brand (정답 brand)
- O 에르메스는 어떤 제품이 유명해? → brand (정답 brand)
- O 구찌 대표 제품 알려줘 → brand (정답 brand)
- O 프라다 나일론 가방 특징은? → brand (정답 brand)
- O 버버리 트렌치코트가 유명한 이유는? → brand (정답 brand)
- O 프랑스 가방 브랜드 추천해줘 → brand (정답 brand)
- O 이탈리아 신발 브랜드 알려줘 → brand (정답 brand)
- O 일본 아웃도어 브랜드는 뭐가 있어? → brand (정답 brand)
- O 영국 명품 브랜드 추천 → brand (정답 brand)
- O 한국 스포츠 브랜드 알려줘 → brand (정답 brand)
- O 독일 운동화 브랜드 → brand (정답 brand)
- O 나는 20대이고 10만 원대 가죽 가방을 찾고 있어. 자전거를 타고 다녀서 내구성이 좋은 제품이면 좋겠어. → recommend (정답 recommend)
- O 30만원 이하 가죽 크로스백 → recommend (정답 recommend)
- O 30만원 이하 천연가죽 토트백 → recommend (정답 recommend)
- O 자전거 출퇴근용 백팩 추천 → recommend (정답 recommend)
- O 50~70만원 가죽 백팩, 튼튼한 거 → recommend (정답 recommend)
- O 자전거 탈 때 메는 가죽 메신저백 → recommend (정답 recommend)
- O 50만원 이하 소가죽 크로스백 추천 → recommend (정답 recommend)
- O 100만원 이상 가죽 가방 추천 → recommend (정답 recommend)
- O 롱샴이랑 루이까또즈 가방 차이가 뭐야? → compare (정답 compare)
- O 구찌와 프라다 비교해줘 → compare (정답 compare)
- O 나이키 vs 아디다스 운동화 뭐가 나아? → compare (정답 compare)

## 질문별 검색 결과

### ko-sroberta · 500자 / 필터 X

- O 루이까또즈는 뭘 잘 만들어? → 루이까또즈·제품, 루이까또즈·개요, Maison Yoshiki Paris·제품특징, Maison Yoshiki Paris·프로필, Dior·기타, Dior·기타, Boucheron·제품특징, Boucheron·개요, Maison Margiela·기타, Maison Margiela·제품특징
- O 롱샴 대표 가방이 뭐야? → Longchamp (company)·제품특징, Longchamp (company)·개요, Longchamp·프로필, Longchamp·제품스펙, Hermès·기타, Hermès·기타, Dior·기타, Dior·기타, Shang Xia·제품특징, Shang Xia·개요
- O 에르메스는 어떤 제품이 유명해? → Hermès·개요, Hermès·개요, Cartier (brand)·제품특징, Cartier (brand)·기타, Kering·기타, Chanel·제품특징, Chanel·개요, Maison Margiela·기타, Maison Margiela·기타
- O 구찌 대표 제품 알려줘 → Gucci·기타, Gucci·기타, Kering·기타, Kering·역사, Versace·개요, Versace·개요, Fendi·개요, Trussardi·제품특징
- O 프라다 나일론 가방 특징은? → 만다리나덕·제품특징, 만다리나덕·제품, Prada·제품특징, Prada·역사, Hervé Chapelier·제품특징, Baggu·제품, Baggu·제품, Louis Quatorze·제품스펙, Louis Quatorze·제품스펙
- O 버버리 트렌치코트가 유명한 이유는? → Burberry·제품특징, Burberry·개요, Alexander McQueen (fashion house)·개요, Alexander McQueen (fashion house)·프로필, Barbour (company)·프로필, Bolongaro Trevor·제품특징, Lewis Leathers·프로필
- O 아디다스 대표 운동화는? → Nike, Inc.·제품, Nike, Inc.·개요, Adidas·기타, Adidas·개요, Adidas Yeezy·개요, Adidas Yeezy·프로필, Crocs·제품특징, Crocs·제품, Skechers·기타, Skechers·제품특징
- O 오니츠카 타이거 신발 특징 → Onitsuka Tiger·개요, Onitsuka Tiger·개요, Toms Shoes·제품, Toms Shoes·제품, Asics·역사, Asics·역사, FEIT·제품특징, FEIT·기타, Birkenstock·제품특징, Birkenstock·개요
- O 빈폴은 어떤 옷을 팔아? → Bean Pole·제품특징, Bean Pole·개요, Topten·제품특징, Topten·개요, Vineyard Vines·제품특징, Ralph Lauren Corporation·제품특징, Ralph Lauren Corporation·제품, Parke & Ronen·제품특징
- O 젠틀몬스터는 뭘 만드는 브랜드야? → Gentle Monster·개요, Gentle Monster·제품특징, Fulton Umbrellas·개요, Big Dog (company)·제품특징, Big Dog (company)·역사, Snorg Tees·제품특징, Imogene + Willie·제품
- O 자라는 어떤 브랜드야? → Zara (retailer)·프로필, Zara (retailer)·기타, 인디텍스·개요, 인디텍스·기타, Brora (retailer)·제품특징, Brora (retailer)·프로필, Lashkaraa·제품특징, Lashkaraa·개요, Barbour (company)·프로필, Barbour (company)·개요
- O 닥터마틴 부츠 특징은? → Dr. Martens·개요, Dr. Martens·제품특징, Timberland (company)·제품특징, Birkenstock·제품특징, Birkenstock·개요, UGG (brand)·개요, UGG (brand)·제품특징, 레드윙 (신발)·제품특징
- O 샤넬 대표 가방은? → Chanel·제품특징, Chanel·개요, Dior·제품특징, Dior·기타, Yves Saint Laurent (fashion house)·제품특징, Yves Saint Laurent (fashion house)·제품, Hermès·프로필, Hermès·제품특징, Louis Vuitton·제품특징, Louis Vuitton·프로필
- O 살바토레 페라가모 구두 특징 → Salvatore Ferragamo (company)·제품특징, Salvatore Ferragamo (company)·기타, Salomon Group·제품특징, Salomon Group·제품, Sergio Rossi·제품특징, Sergio Rossi·개요, Gravati·제품특징, Maurizio Baldassari·제품특징
- X 캠퍼 신발은 어떤 스타일이야? → Salomon Group·제품, Salomon Group·제품특징, Toms Shoes·제품, Toms Shoes·개요, Birkenstock·제품특징, Birkenstock·개요, Saucony·제품특징, Saucony·제품, Crocs·제품특징, Crocs·개요
- O 접을 수 있는 나일론 토트백으로 유명한 프랑스 브랜드는? → Louis Vuitton·프로필, Louis Vuitton·역사, Hermès·기타, Hermès·프로필, Dior·기타, Dior·제품특징, Longchamp (company)·제품특징, Longchamp (company)·개요, Cartier (brand)·프로필
- O 스페인 마요르카 섬에서 시작된 신발 브랜드는? → Camper (company)·프로필, Camper (company)·기타, Joma·프로필, Joma·제품특징, 켈미·개요, 켈미·프로필, Andrés Sardá·프로필, Andrés Sardá·개요, Pedro del Hierro (brand)·프로필, Pedro del Hierro (brand)·제품특징
- O 일본 고베에서 시작한 운동화 브랜드는? → Nike, Inc.·제품, Nike, Inc.·역사, Asics·역사, Asics·개요, 레드윙 (신발)·제품특징, LA Gear·개요, K-Swiss·개요, K-Swiss·제품특징
- 100% 프랑스 가방 브랜드 추천해줘 → Hervé Chapelier, Hervé Chapelier, Hermès, Hermès, Louis Vuitton, Maison Yoshiki Paris, Maison Yoshiki Paris, 루이까또즈, 루이까또즈
- 100% 이탈리아 신발 브랜드 알려줘 → The Original Car Shoe, The Original Car Shoe, Bettanin & Venturi, Bettanin & Venturi, Calzaturificio fratelli soldini, Calzaturificio fratelli soldini, Baldinini, Gravati
- 20% 일본 아웃도어 브랜드는 뭐가 있어? → Columbia Sportswear, Columbia Sportswear, K2 (기업), K2 (기업), 시마노, 시마노, BYN블랙야크, BYN블랙야크, Lafuma, Lafuma
- 100% 영국 명품 브랜드 추천 → Thomas Lyte, Thomas Lyte, Robinson Valentine, G.W. Scott and Sons, Brora (retailer), Grant Macdonald
- 22% 한국 스포츠 브랜드 알려줘 → 톰디어, 톰디어, Munich (sport shoes), Munich (sport shoes), Mitre Sports International, Mitre Sports International, La Sportiva, Dunlop Sport, Dunlop Sport
- 78% 독일 운동화 브랜드 → Birkenstock, Birkenstock, 1. FC Herzogenaurach, 1. FC Herzogenaurach, Dassler brothers feud, Hanwag, Hanwag, Schöffel (company), Schöffel (company)
- 100% 스페인 패션 브랜드 추천해줘 → Balenciaga, Balenciaga, Sfera (retailer), Sfera (retailer), Loewe (fashion brand), Loewe (fashion brand), Pedro del Hierro (brand), Pedro del Hierro (brand), XTG Extreme Game, XTG Extreme Game
- 100% 미국 아웃도어 브랜드 중 오래된 곳 → Outdoor Research, Holden Outerwear, Holden Outerwear, Campmor, Mossy Oak, Mossy Oak, Ibex Outdoor Clothing, Ibex Outdoor Clothing
- 100% 스페인에서 대중적이고 좋은 가방 브랜드는? → Massimo Dutti, Massimo Dutti, Bershka, Bershka, Sfera (retailer), Sfera (retailer), Pull&Bear, Pull&Bear, Stradivarius (fashion retailer)
- 44% 일본에서 국민 운동화 브랜드는? → Nike, Inc., Nike, Inc., Asics, Asics, Reebok, Skechers, Skechers, Koyo Bear, Koyo Bear
- 100% 이탈리아 여행 가면 사 올 만한 가방 → 메트로시티 (브랜드), 메트로시티 (브랜드), O bag, Michela Ferriero, Piquadro, Piquadro, Dolce & Gabbana

### ko-sroberta · 500자 / 필터 O

- O 루이까또즈는 뭘 잘 만들어? → 루이까또즈·제품, 루이까또즈·개요, 루이까또즈·프로필, 루이까또즈·역사, 루이까또즈·역사
- O 롱샴 대표 가방이 뭐야? → Longchamp (company)·제품특징, Longchamp·프로필, Longchamp (company)·개요, Longchamp (company)·개요, Longchamp (company)·기타
- O 에르메스는 어떤 제품이 유명해? → Hermès·개요, Hermès·개요, Hermès·프로필, Hermès·개요, Hermès·제품특징
- O 구찌 대표 제품 알려줘 → Gucci·기타, Gucci·기타, Gucci·기타, Gucci·개요, Gucci·기타
- O 프라다 나일론 가방 특징은? → Prada·제품특징, Prada·역사, Prada·개요, Prada·프로필, Prada·개요
- O 버버리 트렌치코트가 유명한 이유는? → Burberry·제품특징, Burberry·개요, Burberry·역사, Burberry·제품, Burberry·제품특징
- O 아디다스 대표 운동화는? → Adidas·기타, Adidas·개요, Adidas·개요, Adidas·개요, Adidas·프로필
- O 오니츠카 타이거 신발 특징 → Onitsuka Tiger·개요, Onitsuka Tiger·개요, Onitsuka Tiger·역사, Onitsuka Tiger·역사, Onitsuka Tiger·프로필
- O 빈폴은 어떤 옷을 팔아? → Bean Pole·제품특징, Bean Pole·개요, Bean Pole·제품특징, Bean Pole·프로필, Bean Pole·개요
- O 젠틀몬스터는 뭘 만드는 브랜드야? → Gentle Monster·개요, Gentle Monster·제품특징, Gentle Monster·개요, Gentle Monster·기타, Gentle Monster·기타
- O 자라는 어떤 브랜드야? → Zara (retailer)·프로필, Zara (retailer)·기타, Zara (retailer)·제품특징, Zara (retailer)·개요, Zara (retailer)·제품
- O 닥터마틴 부츠 특징은? → Dr. Martens·개요, Dr. Martens·제품특징, Dr. Martens·개요, Dr. Martens·기타, Dr. Martens·기타
- O 샤넬 대표 가방은? → Chanel·제품특징, Chanel·개요, Chanel·제품, Chanel·제품, Chanel·기타
- O 살바토레 페라가모 구두 특징 → Salvatore Ferragamo (company)·제품특징, Salvatore Ferragamo (company)·기타, Salvatore Ferragamo (company)·기타, Salvatore Ferragamo (company)·제품, Salvatore Ferragamo (company)·개요
- O 캠퍼 신발은 어떤 스타일이야? → Camper (company)·기타, Camper (company)·프로필, Camper (company)·개요, Camper (company)·기타, Camper (company)·기타
- O 접을 수 있는 나일론 토트백으로 유명한 프랑스 브랜드는? → Louis Vuitton·프로필, Louis Vuitton·역사, Hermès·기타, Hermès·프로필, Longchamp (company)·제품특징, Longchamp (company)·개요, Longchamp·프로필, Longchamp·제품스펙, Celine (brand)·제품특징, Celine (brand)·프로필
- O 스페인 마요르카 섬에서 시작된 신발 브랜드는? → Camper (company)·프로필, Camper (company)·기타, Joma·프로필, Joma·제품특징, Pedro del Hierro (brand)·프로필, Pedro del Hierro (brand)·제품특징, Loewe (fashion brand)·제품특징, Loewe (fashion brand)·기타, Balenciaga·개요, Balenciaga·개요
- O 일본 고베에서 시작한 운동화 브랜드는? → Asics·역사, Asics·개요, Onitsuka Tiger·개요, Onitsuka Tiger·개요, ABC-Mart·개요, ABC-Mart·프로필, Koyo Bear·프로필, Koyo Bear·제품특징, Mizuno·프로필, Mizuno·제품특징
- 100% 프랑스 가방 브랜드 추천해줘 → Hervé Chapelier, Hervé Chapelier, Hermès, Hermès, Louis Vuitton, Louis Vuitton, Maison Yoshiki Paris, Maison Yoshiki Paris, 루이까또즈, 루이까또즈
- 100% 이탈리아 신발 브랜드 알려줘 → The Original Car Shoe, The Original Car Shoe, Bettanin & Venturi, Bettanin & Venturi, Calzaturificio fratelli soldini, Calzaturificio fratelli soldini, Baldinini, Gravati
- 75% 일본 아웃도어 브랜드는 뭐가 있어? → 시마노, 시마노, Sanyo Shokai, Sanyo Shokai, 몽벨, 몽벨, 한국미즈노, Koyo Bear
- 100% 영국 명품 브랜드 추천 → Thomas Lyte, Thomas Lyte, Robinson Valentine, G.W. Scott and Sons, Brora (retailer), Grant Macdonald
- 100% 한국 스포츠 브랜드 알려줘 → 톰디어, 톰디어, SBENU, SBENU, K2 (기업), K2 (기업), 르까프, 르까프, 프로스펙스, 프로스펙스
- 100% 독일 운동화 브랜드 → Birkenstock, Birkenstock, 1. FC Herzogenaurach, 1. FC Herzogenaurach, Dassler brothers feud, Dassler brothers feud, Hanwag, Hanwag, Adidas, Adidas
- 100% 스페인 패션 브랜드 추천해줘 → Balenciaga, Balenciaga, Sfera (retailer), Sfera (retailer), Loewe (fashion brand), Loewe (fashion brand), Pedro del Hierro (brand), Pedro del Hierro (brand), XTG Extreme Game, XTG Extreme Game
- 100% 미국 아웃도어 브랜드 중 오래된 곳 → Outdoor Research, Outdoor Research, Holden Outerwear, Holden Outerwear, Campmor, Mossy Oak, Mossy Oak, Ibex Outdoor Clothing, Ibex Outdoor Clothing
- 100% 스페인에서 대중적이고 좋은 가방 브랜드는? → Loewe (fashion brand), Loewe (fashion brand), Massimo Dutti, Massimo Dutti, Bershka, Bershka, Sfera (retailer), Sfera (retailer), Pull&Bear, Pull&Bear
- 100% 일본에서 국민 운동화 브랜드는? → Asics, Asics, Mizuno, Mizuno, Koyo Bear, Koyo Bear, Onitsuka Tiger, Onitsuka Tiger, ABC-Mart, ABC-Mart
- 100% 이탈리아 여행 가면 사 올 만한 가방 → O bag, O bag, Piquadro, Piquadro, Dolce & Gabbana, Dolce & Gabbana, 만다리나덕, 만다리나덕, Marina Rinaldi, Marina Rinaldi

### e5-small · 500자 / 필터 X

- O 루이까또즈는 뭘 잘 만들어? → 루이까또즈·프로필, 루이까또즈·제품, Louis Vuitton·제품특징, Louis Vuitton·개요, Louis Quatorze·프로필, Louis Quatorze·제품스펙, Chaumet·제품특징, Chaumet·제품, 캉골·제품특징
- O 롱샴 대표 가방이 뭐야? → Louis Vuitton·프로필, Louis Vuitton·개요, Dior·제품특징, Dior·기타, Dolce & Gabbana·제품특징, Dolce & Gabbana·제품, Longchamp (company)·프로필, Longchamp (company)·제품특징, Kering·제품특징, Kering·역사
- O 에르메스는 어떤 제품이 유명해? → Hermès·개요, Hermès·개요, Armani·제품특징, Uniqlo·기타, Dr. Martens·제품특징, Comme des Garçons·제품특징, Comme des Garçons·개요
- O 구찌 대표 제품 알려줘 → Gucci·개요, Gucci·프로필, Uniqlo·기타, Kering·기타, Kering·제품특징, Gap Inc.·제품특징, Comme des Garçons·제품특징, Comme des Garçons·기타
- O 프라다 나일론 가방 특징은? → Prada·프로필, Prada·제품특징, BAGGU·프로필, BAGGU·제품스펙, Longchamp (company)·제품특징, Longchamp (company)·개요, 만다리나덕·제품특징, 만다리나덕·제품, Dior·제품특징, Dior·기타
- O 버버리 트렌치코트가 유명한 이유는? → Burberry·제품특징, Burberry·개요, Uniqlo·제품특징, Uniqlo·기타, Vans·제품특징, Vans·역사, Abercrombie & Fitch·프로필, Abercrombie & Fitch·개요, Crocs·제품특징
- O 아디다스 대표 운동화는? → Adidas·프로필, Adidas·기타, Asics·제품특징, Asics·기타, Nike, Inc.·제품, Nike, Inc.·개요, Reebok·기타, Vans·제품특징, Vans·기타
- O 오니츠카 타이거 신발 특징 → Onitsuka Tiger·프로필, Onitsuka Tiger·개요, Asics·제품특징, Asics·기타, Uniqlo·제품특징, Uniqlo·기타, Columbia Sportswear·제품특징, Columbia Sportswear·기타, Vans·제품특징, Vans·기타
- O 빈폴은 어떤 옷을 팔아? → Bean Pole·프로필, Bean Pole·제품특징, Marc O'Polo·프로필, Vineyard Vines·프로필, Ralph Lauren Corporation·제품특징, Ralph Lauren Corporation·제품, UGG (brand)·제품특징, UGG (brand)·기타
- O 젠틀몬스터는 뭘 만드는 브랜드야? → Gentle Monster·프로필, Gentle Monster·개요, Kenzo (brand)·프로필, Kenzo (brand)·개요, 블루엘리펀트·기타, 블루엘리펀트·개요, A. Lange & Söhne·제품특징, Salvatore Ferragamo (company)·제품특징
- O 자라는 어떤 브랜드야? → Zara (retailer)·개요, Zara (retailer)·프로필, Cacharel·프로필, Circa (company)·프로필, Circa (company)·개요, 인디텍스·기타, 인디텍스·개요, 신영와코루·프로필, 신영와코루·개요
- O 닥터마틴 부츠 특징은? → Dr. Martens·프로필, Dr. Martens·개요, Alexander McQueen (fashion house)·제품특징, Alexander McQueen (fashion house)·기타, Crocs·제품특징, Comme des Garçons·제품특징, Coach New York·제품특징
- O 샤넬 대표 가방은? → Chanel·제품특징, Chanel·기타, Dior·제품특징, Dior·기타, Hermès·제품특징, Hermès·개요, Louis Vuitton·제품특징, Louis Vuitton·개요, Gucci·기타
- O 살바토레 페라가모 구두 특징 → Salvatore Ferragamo (company)·제품특징, Salvatore Ferragamo (company)·기타, Sergio Rossi·제품특징, Sergio Rossi·개요, Dolce & Gabbana·제품특징, Palazzo Spini Feroni·제품특징, Palazzo Spini Feroni·역사, 스파오·제품특징
- X 캠퍼 신발은 어떤 스타일이야? → 캉골·제품특징, 캉골·제품, Crocs·제품특징, Crocs·제품, Dolce & Gabbana·제품특징, Kering·제품특징, Loro Piana·제품특징
- X 접을 수 있는 나일론 토트백으로 유명한 프랑스 브랜드는? → Dior·제품특징, Dior·기타, Chanel·프로필, Chanel·제품특징, Hermès·제품특징, Hermès·개요, Yves Saint Laurent (fashion house)·제품특징, Yves Saint Laurent (fashion house)·제품, 데카트론·프로필
- X 스페인 마요르카 섬에서 시작된 신발 브랜드는? → Joma·개요, Joma·프로필, Zara (retailer)·프로필, Zara (retailer)·역사, Maison Margiela·프로필, Maison Margiela·개요, Superga (brand)·개요, Superga (brand)·프로필, Puma (brand)·역사, Puma (brand)·역사
- O 일본 고베에서 시작한 운동화 브랜드는? → Asics·역사, Asics·역사, Beams (brand)·프로필, Sanyo Shokai·역사, Sanyo Shokai·프로필, Visvim·프로필, Mizuno·개요, Mizuno·프로필
- 56% 프랑스 가방 브랜드 추천해줘 → Yves Saint Laurent (fashion house), Yves Saint Laurent (fashion house), Lanvin, Dior, Dior, Hermès, Hermès, Louis Vuitton, Louis Vuitton
- 100% 이탈리아 신발 브랜드 알려줘 → Tecnica Group, Nordica (company), Think Pink (clothing), Bettanin & Venturi, Calzaturificio fratelli soldini
- 60% 일본 아웃도어 브랜드는 뭐가 있어? → 시마노, 시마노, 몽벨, 몽벨, Sanyo Shokai, Sanyo Shokai, Asics, Asics, Mizuno, Mizuno
- 57% 영국 명품 브랜드 추천 → Burberry, Burberry, 엄브로, Hilditch & Key, Superdry & Co, Superdry & Co, ME+EM
- 75% 한국 스포츠 브랜드 알려줘 → K2 (기업), K2 (기업), Musinsa, Musinsa, Sports Illustrated, 르까프, 르까프, 기도산업
- 57% 독일 운동화 브랜드 → Adidas, Adidas, Puma (brand), Puma (brand), Thor Steinar, Strauss (company), Deuter Sport
- 100% 스페인 패션 브랜드 추천해줘 → 인디텍스, 인디텍스, Balenciaga, Balenciaga, Bershka, Bershka, Massimo Dutti, Zara (retailer), Zara (retailer)
- 100% 미국 아웃도어 브랜드 중 오래된 곳 → Outdoor Research, Marmot (company), Orvis, Timberland (company), Timberland (company), Patagonia, Inc., Patagonia, Inc.
- 100% 스페인에서 대중적이고 좋은 가방 브랜드는? → Zara (retailer), Zara (retailer), 인디텍스, 인디텍스, Bershka, Massimo Dutti, Mango (retailer), Mango (retailer)
- 44% 일본에서 국민 운동화 브랜드는? → Uniqlo, Uniqlo, Asics, Asics, Nike, Inc., Nike, Inc., Mizuno, Mizuno, 시마노
- 100% 이탈리아 여행 가면 사 올 만한 가방 → Piquadro, Piquadro, Dolce & Gabbana, Dolce & Gabbana, O bag, O bag, 만다리나덕, 만다리나덕, Napapijri

### e5-small · 500자 / 필터 O

- O 루이까또즈는 뭘 잘 만들어? → 루이까또즈·프로필, 루이까또즈·제품, 루이까또즈·개요, Louis Quatorze·프로필, 루이까또즈·기타
- O 롱샴 대표 가방이 뭐야? → Longchamp (company)·프로필, Longchamp·프로필, Longchamp (company)·제품특징, Longchamp (company)·개요, Longchamp (company)·개요
- O 에르메스는 어떤 제품이 유명해? → Hermès·프로필, Hermès·개요, Hermès·개요, Hermès·제품특징, Hermès·개요
- O 구찌 대표 제품 알려줘 → Gucci·개요, Gucci·프로필, Gucci·기타, Gucci·기타, Gucci·제품특징
- O 프라다 나일론 가방 특징은? → Prada·프로필, Prada·제품특징, Prada·개요, Prada·기타, Prada·기타
- O 버버리 트렌치코트가 유명한 이유는? → Burberry·제품특징, Burberry·개요, Burberry·제품특징, Burberry·프로필, Burberry·역사
- O 아디다스 대표 운동화는? → Adidas·프로필, Adidas·기타, Adidas·기타, Adidas·기타, Adidas·제품특징
- O 오니츠카 타이거 신발 특징 → Onitsuka Tiger·프로필, Onitsuka Tiger·개요, Onitsuka Tiger·개요, Onitsuka Tiger·제품특징, Onitsuka Tiger·제품
- O 빈폴은 어떤 옷을 팔아? → Bean Pole·프로필, Bean Pole·제품특징, Bean Pole·개요, Bean Pole·제품특징, Bean Pole·기타
- O 젠틀몬스터는 뭘 만드는 브랜드야? → Gentle Monster·프로필, Gentle Monster·개요, Gentle Monster·제품특징, Gentle Monster·개요, Gentle Monster·기타
- O 자라는 어떤 브랜드야? → Zara (retailer)·개요, Zara (retailer)·프로필, Zara (retailer)·역사, Zara (retailer)·기타, Zara (retailer)·제품
- O 닥터마틴 부츠 특징은? → Dr. Martens·프로필, Dr. Martens·개요, Dr. Martens·제품특징, Dr. Martens·기타, Dr. Martens·기타
- O 샤넬 대표 가방은? → Chanel·제품특징, Chanel·기타, Chanel·프로필, Chanel·개요, Chanel·기타
- O 살바토레 페라가모 구두 특징 → Salvatore Ferragamo (company)·제품특징, Salvatore Ferragamo (company)·기타, Salvatore Ferragamo (company)·프로필, Salvatore Ferragamo (company)·개요, Salvatore Ferragamo (company)·제품
- O 캠퍼 신발은 어떤 스타일이야? → Camper (company)·프로필, Camper (company)·기타, Camper (company)·기타, Camper (company)·개요, Camper (company)·기타
- O 접을 수 있는 나일론 토트백으로 유명한 프랑스 브랜드는? → Hermès·제품특징, Hermès·프로필, Louis Vuitton·프로필, Louis Vuitton·제품특징, Kering·제품특징, Kering·프로필, Celine (brand)·프로필, Celine (brand)·제품특징, Longchamp (company)·제품특징, Longchamp (company)·개요
- O 스페인 마요르카 섬에서 시작된 신발 브랜드는? → Joma·개요, Joma·프로필, Zara (retailer)·프로필, Zara (retailer)·역사, Balenciaga·프로필, Balenciaga·개요, Munich (sport shoes)·프로필, Munich (sport shoes)·제품특징, Camper (company)·프로필, Camper (company)·개요
- O 일본 고베에서 시작한 운동화 브랜드는? → Asics·역사, Asics·역사, Mizuno·개요, Mizuno·프로필, Onitsuka Tiger·프로필, Onitsuka Tiger·개요, Athleta (association football brand)·프로필, Athleta (association football brand)·기타, ABC-Mart·프로필, ABC-Mart·역사
- 100% 프랑스 가방 브랜드 추천해줘 → Lanvin, Lanvin, Hermès, Hermès, Louis Vuitton, Louis Vuitton, Polène, Polène, Hervé Chapelier, Hervé Chapelier
- 100% 이탈리아 신발 브랜드 알려줘 → Tecnica Group, Nordica (company), Think Pink (clothing), Bettanin & Venturi, Calzaturificio fratelli soldini, Calzaturificio fratelli soldini
- 60% 일본 아웃도어 브랜드는 뭐가 있어? → 시마노, 시마노, 몽벨, 몽벨, Sanyo Shokai, Sanyo Shokai, Asics, Asics, Mizuno, Mizuno
- 100% 영국 명품 브랜드 추천 → Burberry, Burberry, Hilditch & Key, ME+EM, New & Lingwood, New & Lingwood, De Beers
- 100% 한국 스포츠 브랜드 알려줘 → K2 (기업), K2 (기업), Musinsa, Musinsa, 르까프, 르까프, 스프리스, 스프리스, SBENU, SBENU
- 100% 독일 운동화 브랜드 → Adidas, Adidas, Puma (brand), Puma (brand), 1. FC Herzogenaurach, 1. FC Herzogenaurach, 잘란도, 잘란도, Dassler brothers feud, Dassler brothers feud
- 100% 스페인 패션 브랜드 추천해줘 → 인디텍스, 인디텍스, Balenciaga, Balenciaga, Bershka, Bershka, Massimo Dutti, Massimo Dutti, Zara (retailer), Zara (retailer)
- 100% 미국 아웃도어 브랜드 중 오래된 곳 → Outdoor Research, Outdoor Research, Marmot (company), Marmot (company), Orvis, Orvis, Timberland (company), Timberland (company), Patagonia, Inc., Patagonia, Inc.
- 100% 스페인에서 대중적이고 좋은 가방 브랜드는? → Loewe (fashion brand), Loewe (fashion brand), Mango, Mango, LOEWE, LOEWE, Zara (retailer), Zara (retailer), 인디텍스, 인디텍스
- 100% 일본에서 국민 운동화 브랜드는? → Asics, Asics, Mizuno, Mizuno, Onitsuka Tiger, Onitsuka Tiger, ABC-Mart, ABC-Mart, Athleta (association football brand), Athleta (association football brand)
- 100% 이탈리아 여행 가면 사 올 만한 가방 → Piquadro, Piquadro, Dolce & Gabbana, Dolce & Gabbana, O bag, O bag, 만다리나덕, 만다리나덕, Gucci, Gucci

### e5-small · 800자 / 필터 X

- O 루이까또즈는 뭘 잘 만들어? → 루이까또즈·프로필, 루이까또즈·제품, Louis Vuitton·제품특징, Louis Vuitton·개요, Louis Quatorze·프로필, Louis Quatorze·제품스펙, Chaumet·제품특징, Chaumet·제품, 캉골·제품특징
- O 롱샴 대표 가방이 뭐야? → Louis Vuitton·프로필, Louis Vuitton·제품, Dior·제품특징, Dolce & Gabbana·제품특징, Dolce & Gabbana·제품, Longchamp (company)·프로필, Longchamp (company)·제품특징, Kering·제품특징, Kering·기타
- O 에르메스는 어떤 제품이 유명해? → Hermès·개요, Hermès·프로필, Armani·제품특징, Uniqlo·기타, Dolce & Gabbana·제품특징, Dr. Martens·제품특징
- O 구찌 대표 제품 알려줘 → Gucci·개요, Gucci·프로필, Kering·기타, Kering·역사, Gap Inc.·제품특징, Hermès·개요, Comme des Garçons·제품특징, Comme des Garçons·기타
- O 프라다 나일론 가방 특징은? → Prada·프로필, Prada·제품특징, Longchamp (company)·제품특징, Longchamp (company)·개요, 만다리나덕·제품특징, 만다리나덕·제품, Dior·제품특징, Dior·기타, The Devil Wears Prada (band)·프로필, The Devil Wears Prada (band)·기타
- O 버버리 트렌치코트가 유명한 이유는? → Burberry·제품특징, Burberry·개요, Uniqlo·제품특징, Uniqlo·기타, Vans·제품특징, Vans·역사, Abercrombie & Fitch·프로필, Crocs·제품특징
- O 아디다스 대표 운동화는? → Adidas·프로필, Adidas·기타, Asics·제품특징, Asics·기타, Nike, Inc.·제품, Nike, Inc.·개요, Reebok·기타, Vans·제품특징, Vans·기타
- O 오니츠카 타이거 신발 특징 → Onitsuka Tiger·프로필, Asics·제품특징, Asics·기타, Uniqlo·제품특징, Uniqlo·기타, Columbia Sportswear·제품특징, Columbia Sportswear·기타, Vans·제품특징, Vans·기타
- O 빈폴은 어떤 옷을 팔아? → Bean Pole·프로필, Bean Pole·제품특징, Chanel·제품특징, Chanel·기타, Marc O'Polo·프로필, Vineyard Vines·프로필, Ralph Lauren Corporation·제품특징, Ralph Lauren Corporation·제품
- O 젠틀몬스터는 뭘 만드는 브랜드야? → Gentle Monster·프로필, Gentle Monster·개요, Kenzo (brand)·프로필, Kenzo (brand)·개요, 블루엘리펀트·기타, 블루엘리펀트·개요, A. Lange & Söhne·제품특징, Salvatore Ferragamo (company)·제품특징
- O 자라는 어떤 브랜드야? → Zara (retailer)·개요, Zara (retailer)·프로필, Cacharel·프로필, Circa (company)·프로필, Circa (company)·개요, 인디텍스·기타, 인디텍스·개요, 신영와코루·프로필, 신영와코루·개요
- O 닥터마틴 부츠 특징은? → Dr. Martens·프로필, Dr. Martens·개요, Alexander McQueen (fashion house)·제품특징, Alexander McQueen (fashion house)·기타, Crocs·제품특징, Comme des Garçons·제품특징, Coach New York·제품특징, Coach New York·역사
- O 샤넬 대표 가방은? → Chanel·제품특징, Chanel·프로필, Dior·제품특징, Dior·기타, Hermès·제품특징, Hermès·개요, Louis Vuitton·제품특징, Louis Vuitton·제품, Gucci·기타
- O 살바토레 페라가모 구두 특징 → Salvatore Ferragamo (company)·제품특징, Salvatore Ferragamo (company)·기타, Sergio Rossi·제품특징, Sergio Rossi·개요, Dolce & Gabbana·제품특징, Dolce & Gabbana·기타, Palazzo Spini Feroni·제품특징, Palazzo Spini Feroni·역사, 스파오·제품특징
- X 캠퍼 신발은 어떤 스타일이야? → 캉골·제품특징, 캉골·제품, Crocs·제품특징, Crocs·기타, Dolce & Gabbana·제품특징, Dolce & Gabbana·제품, Kering·제품특징, Loro Piana·제품특징
- X 접을 수 있는 나일론 토트백으로 유명한 프랑스 브랜드는? → Dior·제품특징, Dior·기타, Chanel·프로필, Chanel·제품특징, Hermès·제품특징, Hermès·개요, Yves Saint Laurent (fashion house)·제품특징, Yves Saint Laurent (fashion house)·제품, 데카트론·프로필
- X 스페인 마요르카 섬에서 시작된 신발 브랜드는? → Joma·개요, Joma·프로필, Zara (retailer)·프로필, Zara (retailer)·역사, Maison Margiela·프로필, Maison Margiela·개요, Superga (brand)·개요, Superga (brand)·프로필, Puma (brand)·역사
- O 일본 고베에서 시작한 운동화 브랜드는? → Asics·역사, Asics·개요, Beams (brand)·프로필, 아다스트리아·역사, Visvim·프로필, Mizuno·개요, Mizuno·프로필
- 56% 프랑스 가방 브랜드 추천해줘 → Yves Saint Laurent (fashion house), Yves Saint Laurent (fashion house), Lanvin, Lanvin, Dior, Dior, Hermès, Hermès, Louis Vuitton
- 100% 이탈리아 신발 브랜드 알려줘 → Tecnica Group, Nordica (company), Think Pink (clothing), Bettanin & Venturi, Calzaturificio fratelli soldini
- 60% 일본 아웃도어 브랜드는 뭐가 있어? → 시마노, 시마노, 몽벨, 몽벨, Sanyo Shokai, Sanyo Shokai, Asics, Asics, Mizuno, Mizuno
- 57% 영국 명품 브랜드 추천 → Burberry, Burberry, 엄브로, Hilditch & Key, Superdry & Co, Superdry & Co, ME+EM
- 75% 한국 스포츠 브랜드 알려줘 → K2 (기업), K2 (기업), Musinsa, Musinsa, Sports Illustrated, 르까프, 르까프, 기도산업
- 57% 독일 운동화 브랜드 → Adidas, Adidas, Puma (brand), Puma (brand), Thor Steinar, Strauss (company), Deuter Sport
- 100% 스페인 패션 브랜드 추천해줘 → 인디텍스, 인디텍스, Balenciaga, Balenciaga, Bershka, Bershka, Massimo Dutti, Zara (retailer), Zara (retailer)
- 100% 미국 아웃도어 브랜드 중 오래된 곳 → Outdoor Research, Marmot (company), Patagonia, Inc., Patagonia, Inc., Orvis, Timberland (company), Timberland (company)
- 100% 스페인에서 대중적이고 좋은 가방 브랜드는? → Zara (retailer), Zara (retailer), 인디텍스, 인디텍스, Bershka, Massimo Dutti, Mango (retailer), Mango (retailer)
- 44% 일본에서 국민 운동화 브랜드는? → Uniqlo, Uniqlo, Asics, Asics, Nike, Inc., Nike, Inc., Mizuno, Mizuno, 시마노
- 100% 이탈리아 여행 가면 사 올 만한 가방 → Dolce & Gabbana, Dolce & Gabbana, O bag, O bag, 만다리나덕, 만다리나덕, Napapijri, Gucci, Gucci

### e5-small · 800자 / 필터 O

- O 루이까또즈는 뭘 잘 만들어? → 루이까또즈·프로필, 루이까또즈·제품, 루이까또즈·개요, Louis Quatorze·프로필, 루이까또즈·기타
- O 롱샴 대표 가방이 뭐야? → Longchamp (company)·프로필, Longchamp·프로필, Longchamp (company)·제품특징, Longchamp (company)·개요, Longchamp (company)·기타
- O 에르메스는 어떤 제품이 유명해? → Hermès·개요, Hermès·프로필, Hermès·개요, Hermès·제품특징, Hermès·제품특징
- O 구찌 대표 제품 알려줘 → Gucci·개요, Gucci·프로필, Gucci·기타, Gucci·기타, Gucci·제품특징
- O 프라다 나일론 가방 특징은? → Prada·프로필, Prada·제품특징, Prada·개요, Prada·기타, Prada·기타
- O 버버리 트렌치코트가 유명한 이유는? → Burberry·제품특징, Burberry·개요, Burberry·제품특징, Burberry·역사, Burberry·프로필
- O 아디다스 대표 운동화는? → Adidas·프로필, Adidas·기타, Adidas·기타, Adidas·제품특징, Adidas·기타
- O 오니츠카 타이거 신발 특징 → Onitsuka Tiger·프로필, Onitsuka Tiger·제품특징, Onitsuka Tiger·제품, Onitsuka Tiger·개요, Onitsuka Tiger·역사
- O 빈폴은 어떤 옷을 팔아? → Bean Pole·프로필, Bean Pole·제품특징, Bean Pole·개요, Bean Pole·제품특징, Bean Pole·개요
- O 젠틀몬스터는 뭘 만드는 브랜드야? → Gentle Monster·프로필, Gentle Monster·개요, Gentle Monster·제품특징, Gentle Monster·개요, Gentle Monster·기타
- O 자라는 어떤 브랜드야? → Zara (retailer)·개요, Zara (retailer)·프로필, Zara (retailer)·역사, Zara (retailer)·역사, Zara (retailer)·기타
- O 닥터마틴 부츠 특징은? → Dr. Martens·프로필, Dr. Martens·개요, Dr. Martens·제품특징, Dr. Martens·개요, Dr. Martens·기타
- O 샤넬 대표 가방은? → Chanel·제품특징, Chanel·프로필, Chanel·기타, Chanel·개요, Chanel·제품
- O 살바토레 페라가모 구두 특징 → Salvatore Ferragamo (company)·제품특징, Salvatore Ferragamo (company)·기타, Salvatore Ferragamo (company)·프로필, Salvatore Ferragamo (company)·개요, Salvatore Ferragamo (company)·제품
- O 캠퍼 신발은 어떤 스타일이야? → Camper (company)·프로필, Camper (company)·기타, Camper (company)·기타, Camper (company)·개요
- O 접을 수 있는 나일론 토트백으로 유명한 프랑스 브랜드는? → Hermès·제품특징, Hermès·프로필, Louis Vuitton·프로필, Louis Vuitton·제품특징, Kering·제품특징, Kering·프로필, Celine (brand)·프로필, Celine (brand)·제품특징, Longchamp (company)·제품특징, Longchamp (company)·개요
- O 스페인 마요르카 섬에서 시작된 신발 브랜드는? → Joma·개요, Joma·프로필, Zara (retailer)·프로필, Zara (retailer)·역사, Balenciaga·프로필, Balenciaga·개요, Munich (sport shoes)·프로필, Munich (sport shoes)·제품특징, Camper (company)·프로필, Camper (company)·개요
- O 일본 고베에서 시작한 운동화 브랜드는? → Asics·역사, Asics·개요, Mizuno·개요, Mizuno·프로필, Onitsuka Tiger·프로필, Onitsuka Tiger·개요, Athleta (association football brand)·프로필, Athleta (association football brand)·기타, ABC-Mart·프로필, ABC-Mart·역사
- 100% 프랑스 가방 브랜드 추천해줘 → Lanvin, Lanvin, Hermès, Hermès, Louis Vuitton, Louis Vuitton, Polène, Polène, Hervé Chapelier, Hervé Chapelier
- 100% 이탈리아 신발 브랜드 알려줘 → Tecnica Group, Nordica (company), Think Pink (clothing), Bettanin & Venturi, Calzaturificio fratelli soldini, Calzaturificio fratelli soldini
- 60% 일본 아웃도어 브랜드는 뭐가 있어? → 시마노, 시마노, 몽벨, 몽벨, Sanyo Shokai, Sanyo Shokai, Asics, Asics, Mizuno, Mizuno
- 100% 영국 명품 브랜드 추천 → Burberry, Burberry, Hilditch & Key, ME+EM, New & Lingwood, New & Lingwood, De Beers
- 100% 한국 스포츠 브랜드 알려줘 → K2 (기업), K2 (기업), Musinsa, Musinsa, 르까프, 르까프, 스프리스, 스프리스, SBENU, SBENU
- 100% 독일 운동화 브랜드 → Adidas, Adidas, Puma (brand), Puma (brand), 1. FC Herzogenaurach, 1. FC Herzogenaurach, 잘란도, 잘란도, Dassler brothers feud, Dassler brothers feud
- 100% 스페인 패션 브랜드 추천해줘 → 인디텍스, 인디텍스, Balenciaga, Balenciaga, Bershka, Bershka, Massimo Dutti, Massimo Dutti, Zara (retailer), Zara (retailer)
- 100% 미국 아웃도어 브랜드 중 오래된 곳 → Outdoor Research, Outdoor Research, Marmot (company), Marmot (company), Patagonia, Inc., Patagonia, Inc., Orvis, Orvis, Timberland (company), Timberland (company)
- 100% 스페인에서 대중적이고 좋은 가방 브랜드는? → Loewe (fashion brand), Loewe (fashion brand), Zara (retailer), Zara (retailer), 인디텍스, 인디텍스, Bershka, Bershka, Massimo Dutti, Massimo Dutti
- 100% 일본에서 국민 운동화 브랜드는? → Asics, Asics, Mizuno, Mizuno, Onitsuka Tiger, Onitsuka Tiger, ABC-Mart, ABC-Mart, Athleta (association football brand), Athleta (association football brand)
- 100% 이탈리아 여행 가면 사 올 만한 가방 → Dolce & Gabbana, Dolce & Gabbana, O bag, O bag, 만다리나덕, 만다리나덕, Gucci, Gucci, Fendi, Fendi