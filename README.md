# 이벤트 로그 파이프라인 (Event Log Pipeline)

웹 서비스에서 발생하는 이벤트를 **생성 → 저장 → 집계 분석 → 시각화**하는 작은 데이터 파이프라인입니다.
`docker compose up` 한 번으로 앱과 DB가 함께 뜨고, 이벤트 생성부터 차트 저장까지 자동으로 실행됩니다.

```
생성(Python) → 저장(MySQL) → 집계(SQL) → 시각화(matplotlib PNG)
```

## 기술 스택

| 구분 | 사용 기술 |
|------|-----------|
| 언어 | Python 3.12 |
| 저장소 | MySQL 8.0 |
| 시각화 | matplotlib |
| 실행 | Docker, Docker Compose |

## 프로젝트 구조

```
event-log-pipeline/
├── app/
│   ├── generator.py    # Step 1. 이벤트 랜덤 생성
│   ├── db.py           # Step 2. MySQL 연결 / 스키마 / 적재
│   ├── analyze.py      # Step 3. 집계 쿼리
│   ├── visualize.py    # Step 5. 차트 PNG 생성
│   └── main.py         # 파이프라인 오케스트레이션
├── sql/
│   └── schema.sql      # events 테이블 DDL
├── output/             # 생성된 차트 PNG (실행 시 자동 저장)
├── k8s/                # 선택 A. 쿠버네티스 매니페스트
├── docs/
│   └── aws-architecture.md   # 선택 B. AWS 아키텍처 설계
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## 1. 실행 방법

### 필요한 도구
- Docker
- Docker Compose (Docker Desktop에 기본 포함)

### 실행

```bash
# 1. 레포 클론
git clone <THIS_REPO_URL>
cd event-log-pipeline

# 2. 전체 스택 실행 (MySQL + 앱이 함께 뜨고, 이벤트 생성→저장→분석→차트까지 자동 실행)
docker compose up --build
```

실행이 끝나면:
- 집계 결과는 **터미널 로그**에 출력됩니다.
- 차트 이미지는 **`output/` 폴더**에 PNG로 저장됩니다.

### 직접 DB 확인 (선택)
```bash
docker compose exec db mysql -uappuser -papppass events_db -e "SELECT event_type, COUNT(*) FROM events GROUP BY event_type;"
```

### 종료
```bash
docker compose down -v   # -v 로 DB 볼륨까지 정리
```

---

## 2. 스키마 설명

```sql
CREATE TABLE events (
    event_id    BIGINT AUTO_INCREMENT PRIMARY KEY,
    event_type  VARCHAR(20)  NOT NULL,   -- page_view | purchase | error
    user_id     INT          NOT NULL,
    session_id  CHAR(36)     NOT NULL,
    page_url    VARCHAR(255) NULL,
    amount      DECIMAL(10,2) NULL,      -- purchase 전용
    error_code  VARCHAR(20)  NULL,       -- error 전용
    event_time  DATETIME     NOT NULL,   -- 이벤트 발생 시각
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,  -- 적재 시각
    KEY idx_event_type (event_type),
    KEY idx_user_id (user_id),
    KEY idx_event_time (event_time)
);
```

**이렇게 설계한 이유:**
- JSON을 통째로 넣지 않고 **필드를 컬럼으로 분리**해, 집계 쿼리가 인덱스를 타고 빠르게 돌도록 했습니다.
- 집계의 기준이 되는 `event_type`, `user_id`, `event_time` 세 컬럼에 **인덱스**를 걸어, 과제의 4가지 분석(타입별/유저별/시간대별/에러비율)을 풀스캔 없이 처리하도록 했습니다.
- 이벤트마다 안 쓰는 필드(`amount`는 purchase만, `error_code`는 error만)는 `NULL`을 허용해 한 테이블로 단순하게 유지했습니다.

---

## Step 1. 이벤트 설계

3가지 이벤트 타입을 생성합니다 (요구사항 2종 이상 충족).

| 이벤트 | 의미 | 비중 |
|--------|------|------|
| `page_view` | 사용자 탐색(트래픽) | 70% |
| `purchase` | 매출 발생 행동(돈) | 20% |
| `error` | 장애 신호(안정성) | 10% |

**왜 이 3종인가:** 서비스 운영자가 실제로 던지는 3가지 질문 — "사람들이 쓰고 있나(트래픽), 결제하나(매출), 터지고 있나(안정성)" — 에 답하기 위해서입니다. 또한 실제 퍼널처럼 조회는 많고 결제는 적고 에러는 드물게 **가중치**를 줘서 데이터가 현실적으로 보이게 했습니다.

## Step 2. 저장소 선택 — 왜 MySQL인가

- 과제의 핵심이 **SQL 집계 분석(Step 3)** 이므로, 집계에 최적화된 관계형 DB가 자연스럽습니다.
- 파일(JSON/CSV)에 저장하면 집계할 때마다 전체를 읽어 직접 계산해야 하지만, MySQL은 `GROUP BY` + 인덱스로 집계를 DB가 처리합니다.
- 실서비스에서 이벤트 로그를 정형 데이터로 다룰 때 가장 흔히 쓰는 검증된 선택지이기도 합니다.

## Step 3. 집계 분석 (`app/analyze.py`)

4개의 SQL 집계를 구현했습니다.

1. **이벤트 타입별 발생 횟수** — `GROUP BY event_type`
2. **유저별 총 이벤트 수 (상위 10명)** — `GROUP BY user_id ORDER BY cnt DESC`
3. **시간대별 이벤트 추이** — `GROUP BY HOUR(event_time)`
4. **에러 이벤트 비율** — `SUM(event_type='error') / COUNT(*)`

## Step 5. 시각화 (`output/`)

| 차트 | 파일 |
|------|------|
| 이벤트 타입별 막대 | `output/events_by_type.png` |
| 시간대별 추이 라인 | `output/events_by_hour.png` |
| 에러 비율 파이 | `output/error_ratio.png` |

![events by type](output/events_by_type.png)
![events by hour](output/events_by_hour.png)
![error ratio](output/error_ratio.png)

---

## 선택 과제

- **선택 A. Kubernetes** — `k8s/` 폴더에 매니페스트 3개 (MySQL Deployment / Service / 이벤트 생성기 Job). 각 리소스의 역할과 선택 이유는 아래 참고.
- **선택 B. AWS 아키텍처** — `docs/aws-architecture.md` 참고.

### 선택 A 보충 설명

| 매니페스트 | 역할 | 선택 이유 |
|------------|------|-----------|
| `mysql-deployment.yaml` | MySQL 파드를 띄움 | DB는 계속 떠 있어야 하므로 Deployment로 관리 |
| `mysql-service.yaml` | DB에 고정된 내부 주소(`mysql`) 부여 | 파드 IP는 바뀌므로, 생성기가 안정적으로 접근할 DNS 이름이 필요 |
| `event-generator-job.yaml` | 이벤트 생성기를 1회 실행 | 생성기는 한 번 돌고 끝나므로 **Deployment가 아니라 Job**이 맞음. Deployment로 두면 끝없이 재시작됨 |

> **솔직한 한계 명시:** 쿠버네티스는 실제 클러스터에 배포·운영해 본 경험은 없습니다. 이번 과제에서는 manifest를 직접 작성하며 각 리소스(Deployment / Service / Job)의 역할과 선택 이유를 이해하는 데 초점을 맞췄습니다. 실제 클러스터 운영은 입사 후 더 깊게 학습하고 싶은 영역입니다.

---

## 3. 구현하면서 고민한 점

- **JSON 통짜 저장 vs 필드 분리**: 요구사항이기도 했지만, JSON으로 넣으면 집계 때마다 애플리케이션이 전부 파싱해야 합니다. 컬럼으로 분리하고 인덱스를 걸어 **집계를 DB에 위임**하는 쪽을 택했습니다.
- **컨테이너 시작 순서**: `docker compose up` 시 앱이 MySQL보다 먼저 떠서 연결에 실패하는 문제가 있었습니다. compose의 `healthcheck` + `depends_on: service_healthy`로 DB가 준비된 뒤 앱이 뜨도록 하고, 추가로 `db.py`에 **재시도 로직**을 넣어 이중으로 방어했습니다.
- **헤드리스 환경의 matplotlib**: 컨테이너엔 디스플레이가 없어 차트 생성 시 크래시가 났습니다. `matplotlib.use("Agg")`로 GUI 없이 파일로 바로 렌더링하도록 해결했습니다.
- **이미지를 DB에 넣을까(선택 B 고민)**: 차트를 RDS BLOB에 넣을지 고민했지만, 바이너리는 DB 용량·백업 비용·성능에 안 좋습니다. **정형 데이터는 RDS, 파일은 S3** 원칙으로 책임을 나눴습니다.

### 시간이 더 있었다면

- 적재를 **배치 INSERT → bulk load(LOAD DATA)** 로 바꿔 대용량에서 더 빠르게 처리.
- 집계 결과를 매번 계산하지 않고 **집계 테이블(daily_event_summary)** 로 미리 적재(롤업)하는 구조 추가.
- 단위 테스트(이벤트 생성 분포, 집계 정확성) 추가.
