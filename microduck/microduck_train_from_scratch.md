# MicroDuck 처음부터 실습: Isaac Sim 확인 → Isaac Lab 학습 → 새 모션 강화학습

> 출처(2026-12 기준 분석):
> - NVIDIA *Getting Started With Isaac Sim* (MicroDuck 편): https://docs.nvidia.com/learning/physical-ai/getting-started-with-isaac-sim/latest/index.html
> - NVIDIA *Getting Started With Isaac Lab — Train a Microduck*: https://docs.nvidia.com/learning/physical-ai/getting-started-with-isaac-lab/latest/train-a-microduck/index.html
>
> 이 노트는 두 코스를 **내 리눅스 노트북(`xyz-stduent@xyz-laptop-02`) 터미널에서 순서대로 따라 하는 실습서**로 다시 정리한 것입니다.
> 마지막 Part C에서는 코스에 없는 **새 모션 2개(둘러보기, 쪼그려 앉기)**를 직접 만들어 강화학습합니다.

---

## 0. 큰 그림 — 두 코스는 무엇이 다른가

| | Isaac Sim 코스 | Isaac Lab "Train a Microduck" 코스 |
|---|---|---|
| 목적 | 로봇을 **가져오고(import)**, 관절·센서가 맞는지 **확인**, ROS 2로 정책 **테스트** | 로봇이 **스스로 서고 걷도록 강화학습(PPO)** |
| 물리 엔진 | PhysX | **Newton + MJWarp** (BAM 서보 모델이 Newton에서만 동작) |
| 필요한 프로그램 | Isaac Sim **6.2** (GUI 앱) | Isaac Lab **3.0** (`uv`가 자동 설치, Isaac Sim 앱 설치 불필요) |
| 로봇 파일 | 코스가 주는 `microduck.urdf` → 직접 import | 코스 저장소의 `microduck_walk.usd` (Git LFS) |
| 화면 보기 | Isaac Sim 창 | 브라우저 뷰어 **Viser** (`--viz viser`) |
| 결과물 | `my_microduck.usda`, 서 있는 자세 확인 | 학습된 정책 `model_XXXX.pt` → `policy.onnx` |

**흐름 한 줄 요약:** Isaac Sim에서 "로봇이 제대로 만들어졌나" 확인 → Isaac Lab에서 "로봇이 어떻게 움직일지" 학습 → (선택) 학습된 ONNX 정책을 다시 Isaac Sim + ROS 2에서 테스트.

### 지난번 "로봇이 넘어진다 / 발 앞쪽만 닿는다" 문제와의 연결
Isaac Sim 코스의 *Poses on a Stand* 레슨이 정확히 이 현상을 설명합니다.

> 관절 드라이브는 **각도를 유지할 뿐**, 무게중심을 발 위에 유지하지는 못한다. 그래서 정책 없이 Play하면 **넘어지는 게 정상**이다.
> 균형은 **학습된 정책**(Part B)이 담당한다. 그 전까지는 몸통을 월드에 고정하는 **Fixed Joint("스탠드")**로 받쳐서 테스트한다.

즉, Isaac Sim에서 정책 없이 세웠을 때 발 앞쪽으로만 버티거나 넘어지는 건 모델 오류라기보다 **"균형 제어기가 없는 상태"**라서 생기는 일입니다. 이 노트의 Part B가 바로 그 균형 제어기를 학습하는 과정입니다.

---

## 표기 규칙 (꼭 읽기)

- 🖥️ **[호스트 터미널]** = 노트북의 일반 터미널. 프롬프트가 `xyz-stduent@xyz-laptop-02:~$` 처럼 보입니다.
- 🖥️ **[호스트 터미널 · ~/IsaacLabTutorial]** = 먼저 `cd ~/IsaacLabTutorial` 를 한 뒤, 그 폴더에서 실행.
- 🪟 **[Isaac Sim GUI]** = Isaac Sim 창에서 마우스로 하는 작업.
- 🌐 **[브라우저]** = Firefox/Chrome에서 주소 열기.
- 코드 블록 하나 = 명령어 하나. **한 줄씩 복사 → 붙여넣기 → Enter.**
- 파이썬 파일 수정은 터미널에 붙여넣지 말고 **VS Code**(`code 파일경로`)로 엽니다.
- 학습/재생 중인 프로그램을 멈출 때는 그 터미널에서 **Ctrl+C**.

---

## Step 0. 내 PC 점검 (10분)

🖥️ **[호스트 터미널]** GPU와 드라이버 확인 (GPU 이름과 메모리(MiB)가 보이면 OK):

```bash
nvidia-smi
```

🖥️ **[호스트 터미널]** uv 설치 여부:

```bash
uv --version
```

`command not found`가 나오면 설치:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

설치 후 **터미널을 닫았다가 새로 열고** `uv --version`을 다시 확인합니다.

🖥️ **[호스트 터미널]** Git LFS 확인 (버전이 나오면 OK):

```bash
git lfs version
```

`'lfs' is not a git command`가 나오면 설치:

```bash
sudo apt install -y git git-lfs
```

```bash
git lfs install
```

🖥️ **[호스트 터미널]** 디스크 여유 공간 확인 (Isaac Lab 의존성 + 캐시로 30 GB 이상 권장):

```bash
df -h ~
```

### 사양 참고
| 항목 | Isaac Sim 6.2 공식 최소 사양 | Isaac Lab 코스 |
|---|---|---|
| OS | Ubuntu 22.04 / 24.04 | Ubuntu, Python 3.12 (uv가 처리) |
| GPU | RTX 4080급, VRAM 16 GB, 드라이버 595.58.03 | NVIDIA GPU (Newton MJWarp) |
| RAM/디스크 | 32 GB / SSD 50 GB | — |

- VRAM이 12 GB 정도인 노트북이면 Isaac Lab 학습 시 `--num_envs 4096` 대신 **`--num_envs 2048` 또는 `1024`**로 줄이세요. 줄이면 같은 반복 수에서 학습 데이터가 적어지므로, 결과가 조금 덜 좋을 수 있습니다.
- 다운로드가 자주 끊기면 `uv` 명령 앞에 `UV_HTTP_TIMEOUT=600 UV_CONCURRENT_DOWNLOADS=2` 를 붙입니다 (지난번 LEO-PC에서 효과 있었던 방법).

---

# Part A. Isaac Sim 코스 — 로봇을 가져오고 확인하기 (선택, 약 2~3시간)

> Isaac Lab 학습(Part B)만 하고 싶으면 Part A는 건너뛰어도 됩니다. Part B는 Isaac Sim 앱 없이 동작합니다.

### A-0. 버전 주의
- 코스는 **Isaac Sim 6.2** 기준입니다. 지금 노트북의 `~/nvidia_dli/isaacsim` 은 다른 버전(5.x)일 수 있어서 **메뉴 이름/위치가 다를 수 있습니다** (지난번 "Show By Type에 Physics가 없다"도 이런 차이일 가능성이 있음).
- 기존 설치는 그대로 두고 6.2를 **별도 폴더 `~/isaacsim`**에 설치하는 걸 권장합니다.

### A-1a. (추천) Isaac Sim 6.2를 파이썬 가상환경(venv)에 설치
기존 버전을 그대로 두고 6.2만 따로 쓰고 싶으면 이 방법을 씁니다. Isaac Sim 6.2는 PyPI 패키지 `isaacsim==6.2.0.0`(Python **3.12** 전용)로도 배포됩니다.

🖥️ **[호스트 터미널]** venv 도구 설치 (Ubuntu 24.04 기본 파이썬이 3.12):

```bash
sudo apt install -y python3.12-venv
```

가상환경 만들기 (폴더 이름 `~/isaacsim62_env`):

```bash
python3.12 -m venv ~/isaacsim62_env
```

가상환경 켜기 (프롬프트 앞에 `(isaacsim62_env)` 가 붙음):

```bash
source ~/isaacsim62_env/bin/activate
```

pip 업그레이드:

```bash
pip install --upgrade pip
```

Isaac Sim 6.2 설치 (용량이 커서 수십 분 걸릴 수 있음):

```bash
pip install "isaacsim[all,extscache]==6.2.0.0" --extra-index-url https://pypi.nvidia.com
```

실행 (첫 실행 때 EULA 동의를 물으면 `Yes` 입력, 셰이더 캐시 생성으로 몇 분 걸림):

```bash
isaacsim
```

| zip 설치 방식 | venv 방식 |
|---|---|
| `cd ~/isaacsim` → `./isaac-sim.sh` | `source ~/isaacsim62_env/bin/activate` → `isaacsim` |
| `./python.sh 스크립트.py` | `python 스크립트.py` (venv 켠 상태에서) |
| `./post_install.sh` | 필요 없음 |

- 매번 **새 터미널을 열 때마다 `source ~/isaacsim62_env/bin/activate`** 부터 실행합니다. 끄려면 `deactivate`.
- 기존 버전(`~/nvidia_dli/isaacsim`)은 venv를 끈 터미널에서 예전처럼 쓰면 됩니다. 서로 영향을 주지 않습니다.
- 지울 때는 `rm -rf ~/isaacsim62_env` 로 폴더만 삭제하면 끝.

### A-1. (대안) zip으로 설치

🌐 **[브라우저]** 아래 파일을 받아 `~/Downloads`에 저장 (공식 문서의 링크):
`https://downloads.isaacsim.nvidia.com/isaac-sim-standalone-6.2.0-linux-x86_64.zip`

🖥️ **[호스트 터미널]**

```bash
mkdir -p ~/isaacsim
```

```bash
cd ~/Downloads
```

```bash
unzip "isaac-sim-standalone-6.2.0-linux-x86_64.zip" -d ~/isaacsim
```

```bash
cd ~/isaacsim
```

```bash
./post_install.sh
```

(선택) 내 PC가 사양에 맞는지 검사:

```bash
./isaac-sim.compatibility_check.sh
```

실행 (첫 실행은 셰이더 캐시 생성으로 몇 분 걸림):

```bash
./isaac-sim.sh
```

### A-2. 코스 파일 받기

🖥️ **[호스트 터미널]** (새 터미널 탭)

```bash
cd ~
```

```bash
git clone https://github.com/isaac-sim/Getting-Started-With-Isaac-Sim.git
```

```bash
cp -rT Getting-Started-With-Isaac-Sim/course-files ~/microduck
```

```bash
ls ~/microduck
```

`authoring  robot-import  ros2_ws  sil  synthetic-data` 가 보이면 성공. 각 폴더는 코스 모듈과 1:1입니다.

| 폴더 | 모듈 |
|---|---|
| `robot-import/` | Building and Importing Robots (로봇 가져오기) |
| `authoring/` | Authoring Simulation-Ready Assets (방·공 만들기) |
| `sil/`, `ros2_ws/` | Software-in-the-Loop Testing (ROS 2로 정책 실행) |
| `synthetic-data/` | 합성 데이터로 공 인식 |

### A-3. Isaac Sim 기본 조작 (레슨 *Getting Around Isaac Sim*)
🪟 **[Isaac Sim GUI]**
1. **Create > Mesh > Cube** → `/World/Cube` 생성. 뷰포트 위에서 **F** = 화면 맞춤, **우클릭 + W/A/S/D** = 비행.
2. **Create > Physics > Physics Scene** → 중력(−Z, 9.81) 추가.
3. Play → 큐브는 안 떨어짐 (물리 속성이 없는 시각 메쉬라서).
4. Stage 패널에서 `Cube` **우클릭 → Add > Physics > Rigid Body with Colliders Preset** → 다시 Play → 떨어짐.

> 핵심 개념: USD에서 장면 = **stage**, 물체 하나 = **prim**, 위치 = **transform**. 물리는 "속성(API)"을 붙여야만 작동합니다.

### A-4. URDF로 MicroDuck 가져오기 (레슨 *Import the Duck URDF*)
🪟 **[Isaac Sim GUI]**
1. **File > Import** → `/home/xyz-stduent/microduck/robot-import/urdf/microduck.urdf` 선택 (`~` 대신 전체 경로 입력).
2. 오른쪽 **Import options**
   - **USD Output** 폴더 버튼 → `/home/xyz-stduent/microduck/robot-import`
   - **Colliders**: *Collision From Visuals* **끔**, *Allow Self-Collision* **끔**
   - **Base Type**: **Mobile** (Source로 두면 공중에 고정됨)
3. **Import** → Stage에 `microduck` (Geometry, Physics, Materials …)
4. `microduck` 선택 → Property의 **Variants > Physics** 를 **`physx`** 로 (안 하면 바디·조인트가 없는 껍데기 상태)
5. ✅ 확인: `Physics` 아래 14개 조인트(`left_hip_yaw` … `right_ankle`), `Geometry/trunk_base`에 Articulation Root.
6. 뷰포트 눈 아이콘 → **Show By Type > Physics > Colliders > All** → 초록색 충돌체 25개(머리 껍데기, 목, 몸통, 다리, **발바닥**) 확인.
7. **File > Save As** → `~/microduck/robot-import/my_microduck.usda`

> 지난번 NVIDIA 호스팅 USD(`microduck_walk.usd`)는 PhysX용으로 손봐야 했지만(`microduck_physx_fix.py`), **이 URDF import 경로는 코스가 PhysX용으로 검증한 방법**입니다. Isaac Sim에서 볼 목적이면 이쪽을 쓰는 게 훨씬 편합니다.

### A-5. 드라이브 확인·보정 (레슨 *Drive and Test Your Duck*)
🪟 **[Isaac Sim GUI]** `my_microduck.usda` 열기
1. `microduck/Physics/left_knee` → **Drive > Angular**: Stiffness `0.00968`, Damping `0.00093`, Max Force `0.96` 확인.
   - 패널 값은 **도(degree) 단위**: 0.5544 N·m/rad ÷ 57.3 ≈ 0.00968.
2. `neck_pitch` 는 import 버그로 값이 비어 있음 → Stiffness `0.009676`, Damping `0.000925`, **Joint (PhysX) > Advanced > Armature** `0.0018` 직접 입력.
3. `left_hip_yaw` 클릭 → Shift+클릭 `right_ankle` (14개 전체 선택) → **Joint Friction** `0.0048`.
4. **File > Save**.

### A-6. 스탠드 위에서 자세 바꾸기 (레슨 *Poses on a Stand*)
🪟 **[Isaac Sim GUI]**
1. **File > New** (저장 안 함) → **Create > Physics > Physics Scene** → **Create > Physics > Ground Plane**
2. **File > Save As** → `~/microduck/robot-import/05-poses.usda`
3. **File > Add Reference** → `my_microduck.usda` → 생긴 prim 이름을 **`Duck`** 으로 변경 (스크립트가 `/World/Duck`을 찾음)
4. `Duck` Transform **Translate Z = 0.125** (서 있을 때 발이 몸통보다 0.125 m 아래)
5. `Duck > Geometry > trunk_base` 선택 → **Create > Physics > Joint > Fixed Joint** (= 스탠드)
6. **Window > Script Editor** → **File > Open** → `~/microduck/robot-import/scripts/05_pose_keys.py` → **Run (Ctrl+Enter)**
7. Play → 뷰포트 클릭 후 키보드: **1** 서기, **2** 앉기, **3** 올려다보기, **0** 관절 오차 출력
   - ✅ 서기 자세에서 모든 관절 오차 3° 이내.

> 💡 실험: 5번의 Fixed Joint를 지우고 Play → 넘어짐. "드라이브 ≠ 균형"을 눈으로 확인하는 실험입니다.

### A-7. (선택) 학습된 정책으로 걷기 — ROS 2 필요 (레슨 *Walking With a Learned Policy*)
- `~/microduck/sil/duck_walk.onnx` (입력 61, 출력 14)를 ROS 2 노드 `microduck_runner`가 50 Hz로 실행해서 Isaac Sim의 오리를 걷게 합니다.
- ROS 2 환경(Isaac ROS 컨테이너 등)이 있는 PC에서만 가능합니다. 정책 입력 61개 구성:

| 입력 | 개수 |
|---|---|
| 몸통 각속도 | 3 |
| 투영 중력(기울기) | 3 |
| 관절 위치 | 14 |
| 관절 속도 | 14 |
| 이전 행동 | 14 |
| 명령: 속도(3) + 머리 자세(4) + 몸 자세(6) | 13 |

→ Part C에서 **"머리 자세(4)"와 "몸 자세(6)" 명령 칸을 새 모션에 활용**합니다.

---

# Part B. Isaac Lab 코스 — MicroDuck을 강화학습으로 세우고 걷게 하기

### B-0. 이 코스의 두 가지 진행 방법
| 방법 | 설명 | 추천 |
|---|---|---|
| **① 완성본(reference)으로 진행** | 모든 태스크가 이미 등록된 코드에서 시작. 명령어만 따라 치면서 레슨 본문으로 코드를 "읽으며" 이해 | ✅ 초보자에게 추천 |
| ② 빈 뼈대(scaffold)에서 직접 타이핑 | 레슨마다 `robot.py`, `env_cfg.py` 등에 코드를 직접 추가 | 코드를 깊이 익히고 싶을 때 |

아래는 **①번** 기준입니다. ②로 하고 싶으면 B-1의 `git switch` 줄만 표의 다른 줄로 바꾸면 됩니다.

### B-1. 프로젝트 준비 (레슨 *Project Setup*, 30~60분)

🖥️ **[호스트 터미널]**

```bash
cd ~
```

```bash
git clone --no-checkout https://github.com/isaac-sim/IsaacLabTutorial.git
```

```bash
cd ~/IsaacLabTutorial
```

```bash
git lfs install --local
```

```bash
git tag microduck-reference 917689a8876cfc154ab0216d5f378622ab9d1322
```

①번(완성본) — 내 작업 브랜치를 완성본 위에 만들기:

```bash
git switch --create my-microduck microduck-reference
```

(②번을 원하면 위 대신 이 줄: `git switch --create learning-path-microduck 3d4f3d7836245caa49c5906bf79f40554504e604`)

에셋(USD, 체크포인트) 다운로드 → 의존성 설치 → 태스크 목록:

```bash
git lfs pull
```

```bash
uv sync --locked
```

```bash
uv run isaaclab list_envs
```

✅ `Course-Microduck-Inspect-v0`, `-Passive-`, `-Balance-`, `-BalanceHead-`, `-Track-`, `-Walk-`, `-LessSlip-`, `-Rough-` 가 보이면 성공.

```bash
ls checkpoints/microduck
```

✅ `balance.pt  balance-head.pt  walk.pt  comparison-baseline.pt  comparison-less-slip.pt` (미리 학습된 정책).

🖥️ **[호스트 터미널 · ~/IsaacLabTutorial]** 로봇 설정 테스트 (레슨 2):

```bash
uv run pytest -q tests/test_microduck_robot.py
```

✅ `3 passed`.

### 주요 파일 지도
```
IsaacLabTutorial/
├── checkpoints/microduck/          ← 미리 학습된 정책 (.pt)
├── scripts/                        ← head_agent.py, evaluate.py, evaluate_pushes.py, inspect_terrain.py
├── logs/rsl_rl/<실험이름>/<날짜시간>/ ← 내가 학습한 결과가 쌓이는 곳 (model_*.pt)
└── src/isaaclab_tutorial/tasks/velocity/
    ├── config/microduck/
    │   ├── robot.py      ← 관절 이름 14개, 서기 자세, BAM 서보 모델
    │   ├── scene.py      ← 바닥, 로봇, 접촉 센서, 조명
    │   ├── control.py    ← 행동(관절 오프셋), 명령(속도/머리/몸 자세)
    │   ├── managers.py   ← 관측(61개), 이벤트(랜덤화·밀기), 종료 조건
    │   ├── env_cfg.py    ← 태스크별 보상 + 환경 설정  ★ Part C에서 수정
    │   ├── walking.py    ← 걷기용 보상 15개 + 커리큘럼
    │   ├── agents/rsl_rl_ppo_cfg.py ← PPO 설정  ★ Part C에서 수정
    │   └── __init__.py   ← register_task(...) 로 태스크 등록  ★ Part C에서 수정
    └── mdp/rewards.py    ← 보상 함수들 (upright, head_pose_tracking, foot_slip …)
```

VS Code로 프로젝트 열기:

```bash
code ~/IsaacLabTutorial
```

### B-2. 뷰어(Viser) 사용법 — 모든 재생 명령 공통
1. `--viz viser` 가 붙은 명령을 실행하면 터미널에 `http://localhost:8080` 같은 **주소**가 찍힙니다.
2. 🌐 **[브라우저]** 그 주소를 엽니다. 새 시뮬레이션을 시작할 때마다 **새로고침**.
3. 끝낼 때는 터미널에서 **Ctrl+C**.
4. 브라우저 대신 창으로 보고 싶으면 `--viz viser` 를 `--viz newton` 으로 바꿔 보세요 (설치된 뷰어에 따라 다름).

### B-3. 단순 에이전트 (레슨 *Run Simple Agents*, 15분)
🖥️ **[호스트 터미널 · ~/IsaacLabTutorial]**

제로 에이전트 — 14개 관절 오프셋을 계속 0으로 (= 서기 자세 유지만 시도):

```bash
uv run --extra viser isaaclab zero_agent --task Course-Microduck-Passive-v0 --num_envs 16 --viz viser
```

👀 관찰: 몸이 기울다가 넘어지고 → 자동 리셋. (Part A-6에서 본 "드라이브 ≠ 균형"과 같은 현상)

랜덤 에이전트 — 매 20 ms 마다 무작위 목표:

```bash
uv run --extra viser isaaclab random_agent --task Course-Microduck-Passive-v0 --num_envs 16 --viz viser
```

머리 흔들기 (몸통 고정, `head_yaw`에 사인파 0.15 rad / 2초):

```bash
uv run --extra viser python scripts/head_agent.py --steps 1500 --real-time --viz viser
```

> 개념: 모든 에이전트는 `env.step(action)` 한 줄로 동작. 16마리 × 14관절 → action 모양 `(16, 14)`.

### B-4. 균형 학습 (레슨 *Learn to Balance*)

**보상 5개 (= 로봇에게 주는 점수표)**
| 항목 | 비유 | 가중치 |
|---|---|---|
| `upright` | 몸통 위 수평계 기포를 가운데로 | +2.0 |
| `still_xy` | 수평 속도계 0 유지 | +1.0 |
| `still_yaw` | 회전 속도계 0 유지 | +1.0 |
| `action_rate` | 갑작스러운 목표 변경에 벌점 | −0.1 |
| `joint_limits` | 관절 한계 근처에 벌점 | −1.0 |

① **빠른 테스트** (1분 이내, 128마리 × 24스텝 × 50회 = 153,600 샘플):

```bash
uv run isaaclab train --task Course-Microduck-Balance-v0 --rl_library rsl_rl --num_envs 128 --max_iterations 50 --seed 42 --run_name first_balance
```

재생 (`latest` = 가장 최근 학습 결과):

```bash
uv run --extra viser isaaclab play --task Course-Microduck-Balance-v0 --rl_library rsl_rl --num_envs 1 --checkpoint latest --viz viser --real-time
```

② **미리 학습된 정책** 보기:

```bash
uv run --extra viser isaaclab play --task Course-Microduck-Balance-v0 --rl_library rsl_rl --num_envs 16 --checkpoint checkpoints/microduck/balance.pt --viz viser --real-time
```

③ **전체 학습** (30분 이내 / GPU에 따라 더 걸림, VRAM 부족 시 `--num_envs 2048`):

```bash
uv run isaaclab train --task Course-Microduck-Balance-v0 --rl_library rsl_rl --num_envs 4096 --max_iterations 2000 --seed 42
```

**학습 곡선 보기** — 학습 중에 터미널을 하나 더 열어서:

🖥️ **[호스트 터미널 · ~/IsaacLabTutorial]** (두 번째 터미널)

```bash
cd ~/IsaacLabTutorial
```

```bash
uv run tensorboard --logdir logs/rsl_rl --host 127.0.0.1 --port 6006
```

🌐 **[브라우저]** `http://localhost:6006` → `Train/mean_reward`, `Episode_Reward/upright` 등이 올라가는지 확인.

**정량 평가** — 제로 에이전트 vs 학습 정책 (16회 시험):

```bash
uv run python scripts/evaluate.py --task Course-Microduck-Balance-v0 --agent zero --case stand --trials 16 --output results/balance-zero.json
```

```bash
uv run python scripts/evaluate.py --task Course-Microduck-Balance-v0 --case stand --trials 16 --checkpoint checkpoints/microduck/balance.pt --output results/balance.json
```

내가 학습한 체크포인트 찾기 (숫자가 가장 큰 `model_*.pt` 사용, 2000회 학습이면 `model_1999.pt`):

```bash
find logs/rsl_rl/course_microduck_balance -type f -name 'model_*.pt' | sort -V
```

공식 참고 결과:
| 에이전트 | 20초 버팀 | 평균 생존 | 수평 속도 오차 |
|---|---|---|---|
| 제로 | 0/16 | 1.21 s | 0.0980 m/s |
| 학습된 균형 | 16/16 | 20.00 s | 0.0007 m/s |

### B-5. 머리 수평 유지 추가 (BalanceHead)
균형 보상 5개에는 "머리를 앞으로" 같은 조건이 없어서, 균형 정책은 **머리를 83.7° 기울인 채** 섭니다. `head_pose` 보상(목·머리 4관절을 기본 자세로, 가중치 2.0, 허용오차 0.5 rad)을 추가하고 **기존 균형 정책에서 이어서 학습(fine-tune)**합니다.

빠른 확인 (2회):

```bash
uv run isaaclab train --task Course-Microduck-BalanceHead-v0 --rl_library rsl_rl --num_envs 64 --max_iterations 2 --seed 43 --checkpoint checkpoints/microduck/balance.pt --no-resume_optimizer_state agent.algorithm.learning_rate=0.0003
```

전체 이어 학습 (15분 이내):

```bash
uv run isaaclab train --task Course-Microduck-BalanceHead-v0 --rl_library rsl_rl --num_envs 4096 --max_iterations 1000 --seed 43 --checkpoint checkpoints/microduck/balance.pt --no-resume_optimizer_state --run_name head_level agent.algorithm.learning_rate=0.0003
```

미리 학습된 것 보기:

```bash
uv run --extra viser isaaclab play --task Course-Microduck-BalanceHead-v0 --rl_library rsl_rl --num_envs 16 --checkpoint checkpoints/microduck/balance-head.pt --viz viser --real-time
```

| 정책 | 20초 버팀 | 평균 머리 기울기 |
|---|---|---|
| 균형만 | 16/16 | 83.7° |
| 균형 + 머리 | 16/16 | **3.2°** |

> 플래그 뜻: `--checkpoint` = 이 정책에서 시작, `--no-resume_optimizer_state` = 옵티마이저는 새로, `agent.algorithm.learning_rate=0.0003` = 학습률을 낮춰 기존 실력을 덜 망가뜨림.

**(선택) 옆에서 밀기 테스트:**

```bash
uv run python scripts/evaluate_pushes.py --checkpoint checkpoints/microduck/balance-head.pt --speeds 0.1 0.2 0.4 --output results/balance-pushes
```

### B-6. 걷기 학습 (레슨 *Learn to Walk*)
- 명령: 전후 ±0.4 m/s, 좌우 ±0.3 m/s, 회전 ±1 rad/s, 3~8초마다 바뀜.
- 보상 추가: `track_lin_vel`(+4), `track_ang_vel`(+4), `air_time`(+3, 발이 0.125~0.3초 떠 있으면 점수), `foot_slip`(−0.1, 디딘 발이 미끄러지면 벌점).
- **커리큘럼**: `action_rate` 벌점을 3000 → 7000회에 걸쳐 −0.2 → −1.0 으로 점점 키움.
- **좌우 대칭 증강**: 모든 샘플을 좌우 뒤집은 것까지 학습 → 한 발만 앞에 두는 "절뚝" 보행 방지.

빠른 확인:

```bash
uv run isaaclab train --task Course-Microduck-Walk-v0 --rl_library rsl_rl --agent rsl_rl_with_symmetry_cfg_entry_point --num_envs 64 --max_iterations 2 --seed 42
```

미리 학습된 걷기 정책 (8,000회, 대칭 증강):

```bash
uv run --extra viser isaaclab play --task Course-Microduck-Walk-v0 --rl_library rsl_rl --num_envs 4 --checkpoint checkpoints/microduck/walk.pt --viz viser --real-time
```

명령 하나씩 고정해서 보기 (15초 안에 Viser 열기; `--case` 를 `stand/backward/left/right/turn_left/turn_right` 로 바꿔 보기):

```bash
uv run --extra viser python scripts/evaluate.py --task Course-Microduck-Walk-v0 --case forward --trials 1 --checkpoint checkpoints/microduck/walk.pt --start-delay 15 --real-time --viz viser --output results/forward.json
```

보행 검사 (발이 번갈아 앞서는지 + 속도 추종 오차):

```bash
uv run python scripts/evaluate.py --task Course-Microduck-Walk-v0 --case all --trials 16 --seed 123 --checkpoint checkpoints/microduck/walk.pt --check-gait --output results/walk-gait.json
```

전체 학습 (**수 시간 이상**, 기본 50,000회. 노트북이면 `--max_iterations 8000` 정도로 시작해 보기):

```bash
uv run isaaclab train --task Course-Microduck-Walk-v0 --rl_library rsl_rl --agent rsl_rl_with_symmetry_cfg_entry_point --num_envs 4096 --max_iterations 50000 --seed 42
```

**ONNX 내보내기:** `play`를 한 번 실행하면 체크포인트 옆 `exported/policy.pt`, `exported/policy.onnx` 가 자동 생성됩니다 (`walk.pt`면 `checkpoints/microduck/exported/`). 이 ONNX가 Part A-7(ROS 2)이나 실물 로봇으로 가는 파일입니다. 입력 61 → 출력 14, 50 Hz.

### B-7. 보상 실험 (레슨 7~9, 읽기 + 실습)
**보상 제거 실험 결과(10,000회)** — 하나씩 껐을 때:
| 레시피 | 수평 추종 오차 | 발 교대 테스트 |
|---|---|---|
| 기본 | 0.035 m/s | 29/32 |
| 선속도 추종 끔 | 0.201 m/s | 0/32 |
| 회전 추종 끔 | (회전 오차 0.15→1.28 rad/s) | 32/32 |
| air_time 끔 | 0.026 m/s | 12/32 |

→ **교훈:** 한 보상을 끄면 다른 능력이 무너진다. 보상은 서로 경쟁하는 "요청"들의 모음.

**미끄럼 벌점 강화 실험 (LessSlip, foot_slip −0.1 → −0.5)** — 같은 `walk.pt`에서 250회씩 이어 학습, 커리큘럼 끔:

```bash
uv run isaaclab train --task Course-Microduck-Walk-v0 --rl_library rsl_rl --agent rsl_rl_with_symmetry_cfg_entry_point --num_envs 4096 --max_iterations 250 --seed 43 --checkpoint checkpoints/microduck/walk.pt --no-resume_optimizer_state --run_name comparison_baseline env.curriculum=null agent.algorithm.learning_rate=0.0001
```

```bash
uv run isaaclab train --task Course-Microduck-LessSlip-v0 --rl_library rsl_rl --agent rsl_rl_with_symmetry_cfg_entry_point --num_envs 4096 --max_iterations 250 --seed 43 --checkpoint checkpoints/microduck/walk.pt --no-resume_optimizer_state --run_name comparison_less_slip env.curriculum=null agent.algorithm.learning_rate=0.0001
```

비교 평가 (미리 학습된 두 체크포인트로 바로 해볼 수 있음):

```bash
uv run python scripts/evaluate.py --task Course-Microduck-Walk-v0 --trials 16 --seed 123 --check-gait --checkpoint checkpoints/microduck/comparison-baseline.pt --output results/comparison-baseline.json
```

```bash
uv run python scripts/evaluate.py --task Course-Microduck-LessSlip-v0 --trials 16 --seed 123 --check-gait --checkpoint checkpoints/microduck/comparison-less-slip.pt --output results/comparison-less-slip.json
```

공식 결과: 전진에서는 오히려 발목 속도 0.0449→0.0498, 추종 오차 0.0318→0.0342로 **나빠짐**. → "벌점을 세게 주면 좋아질 것"이라는 직관을 **측정으로 확인**해야 한다는 레슨.

### B-8. (선택) 울퉁불퉁한 지형 (레슨 *Rough Terrain*)

```bash
uv run --extra viser python scripts/inspect_terrain.py --viz viser --real-time
```

```bash
uv run isaaclab train --task Course-Microduck-Rough-v0 --rl_library rsl_rl --num_envs 64 --max_iterations 2 --seed 42
```

기어 유격(backlash) 모델까지 넣어 학습 (실물 이식용):

```bash
uv run isaaclab train --task Course-Microduck-Walk-v0 --rl_library rsl_rl --num_envs 64 --max_iterations 2 --seed 42 presets=backlash
```

---

# Part C. 새 모션 강화학습 — 내가 직접 태스크 만들기

### C-0. 새 모션을 만드는 공식 (모든 태스크가 이 4단계)
1. **명령(command)** — 로봇에게 "무엇을 할지" 알려주는 입력. 정책이 관측으로 보므로, 명령이 바뀌면 행동도 바뀔 수 있음.
2. **보상(reward)** — 명령을 잘 따르면 점수. `mdp/rewards.py`의 함수를 재사용하거나 새로 작성.
3. **환경 설정 클래스** — `env_cfg.py`에 기존 클래스를 상속해서 명령 범위·보상만 바꿈.
4. **등록** — `__init__.py`에 `register_task("이름", "환경Cfg", "러너Cfg")` → `Course-Microduck-이름-v0` 생성.

> **왜 기존 정책에서 이어서 학습하나?** 처음부터 학습하면 "서는 법"부터 다시 배워야 합니다. `balance-head.pt`에서 시작하면 이미 서는 법을 아는 상태에서 새 동작만 배우므로 훨씬 빠릅니다. 관측 61개 구성이 같아서 그대로 이어 붙일 수 있습니다.

이번에 만들 두 모션:
| 태스크 | 새 동작 | 사용하는 명령 칸 | 새로 쓰는 코드 |
|---|---|---|---|
| **LookAround** (둘러보기) | 서 있는 채로 목·머리를 무작위 목표 방향으로 돌림 | `head_pose` (4) | 설정만 (쉬움) |
| **Squat** (쪼그려 앉기) | 명령된 높이만큼 몸통을 낮췄다 올림 | `body_pose`의 3번째 칸(z) | **새 보상 함수** 작성 |

> 참고: 기본 걷기 레시피에서 `body_pose` 명령은 관측에만 들어가고 보상은 꺼져 있습니다 (`control.py` 주석). 그래서 이 칸을 "목표 몸통 높이"로 쓰기로 정해도 기존 태스크와 충돌하지 않습니다.

### C-1. 새 보상 함수 파일 만들기
🖥️ **[호스트 터미널 · ~/IsaacLabTutorial]** VS Code로 새 파일 열기 (없으면 빈 파일이 열림):

```bash
code src/isaaclab_tutorial/tasks/velocity/config/microduck/my_motions.py
```

아래 내용을 **그대로 붙여넣고 저장(Ctrl+S)**:

```python
"""My new MicroDuck motions: reward terms used by the LookAround and Squat tasks."""

from __future__ import annotations

import torch

from isaaclab.managers import SceneEntityCfg


def trunk_height_tracking(
    env,
    command_name: str,
    nominal_height: float,
    std: float,
    asset_cfg: SceneEntityCfg = SceneEntityCfg("robot"),
) -> torch.Tensor:
    """Reward the trunk for being at ``nominal_height + command[:, 2]`` meters above the (flat) ground.

    ``command[:, 2]`` is the z entry of the ``body_pose`` command: 0.0 = normal standing, -0.04 = 4 cm lower.
    Gaussian kernel: 1.0 at the target, about 0.37 when the error equals ``std``.
    """
    asset = env.scene[asset_cfg.name]
    trunk_z = asset.data.root_link_pos_w.torch[:, 2]
    target_z = nominal_height + env.command_manager.get_command(command_name)[:, 2]
    error = torch.nan_to_num(trunk_z - target_z, nan=1.0, posinf=1.0, neginf=1.0)
    return torch.exp(-torch.square(error / std))
```

> 코드 설명
> - `root_link_pos_w` = 루트 링크(`trunk_base`)의 월드 위치. `[:, 2]` = z(높이). 평평한 바닥(z=0) 기준이라 높이 = z.
> - `get_command("body_pose")[:, 2]` = 이번에 받은 "몸 자세 명령"의 z 칸.
> - `exp(-(오차/std)²)` = 목표에 딱 맞으면 1, 멀어질수록 0. 기존 `upright` 보상과 같은 모양.
> - `nan_to_num` = 시뮬레이션이 폭주했을 때 학습이 깨지지 않게 하는 안전장치 (기존 보상들과 같은 관례).

### C-2. 환경 설정 추가 (`env_cfg.py`)

```bash
code src/isaaclab_tutorial/tasks/velocity/config/microduck/env_cfg.py
```

**(1) 파일 위쪽 import 줄들 아래에 한 줄 추가:**

```python
from .my_motions import trunk_height_tracking
```

**(2) 파일 맨 아래에 붙여넣기:**

```python
# ---------------------------------------------------------------------------
# My new motions
# ---------------------------------------------------------------------------


@configclass
class LookAroundEnvCfg(BalanceHeadEnvCfg):
    """Stand still while turning the neck/head toward random targets (head_pose command)."""

    def __post_init__(self):
        super().__post_init__()  # BaseEnvCfg zeroes every command; widen only the head ranges below.
        # Offsets from the nominal head pose [rad]: neck_pitch, head_pitch, head_yaw, head_roll.
        self.commands.head_pose.ranges = ((-0.4, 0.4), (-0.4, 0.4), (-0.7, 0.7), (-0.1, 0.1))
        self.commands.head_pose.resampling_time_range = (1.5, 3.0)


@configclass
class SquatRewardsCfg(BalanceHeadRewardsCfg):
    """Balance + level head + follow the commanded trunk height."""

    trunk_height = Reward(
        func=trunk_height_tracking,
        weight=3.0,
        params={"command_name": "body_pose", "nominal_height": 0.125, "std": 0.01},
    )


@configclass
class SquatEnvCfg(BalanceHeadEnvCfg):
    """Lower the trunk by up to 4 cm on command, then rise again."""

    rewards = SquatRewardsCfg()

    def __post_init__(self):
        super().__post_init__()
        # body_pose has 6 entries; only the 3rd (z, meters) varies: 0.0 = stand, -0.04 = 4 cm lower.
        self.commands.body_pose.ranges = ((0.0, 0.0), (0.0, 0.0), (-0.04, 0.0), (0.0, 0.0), (0.0, 0.0), (0.0, 0.0))
        self.commands.body_pose.resampling_time_range = (2.0, 4.0)
```

> 왜 이렇게 쓰나?
> - `BalanceHeadEnvCfg`를 상속 → 균형 보상 5개 + 머리 보상을 그대로 물려받음.
> - `super().__post_init__()`가 모든 명령을 0으로 만든 **뒤에** 원하는 명령 범위만 다시 넓힘. (순서가 바뀌면 다시 0이 됨)
> - `nominal_height=0.125` = 코스가 쓰는 서 있을 때의 몸통 높이 (`robot.py`의 초기 높이와 같음).

### C-3. PPO 러너 추가 (`agents/rsl_rl_ppo_cfg.py`)

```bash
code src/isaaclab_tutorial/tasks/velocity/config/microduck/agents/rsl_rl_ppo_cfg.py
```

**파일 맨 아래에 붙여넣기:**

```python
@configclass
class LookAroundPPORunnerCfg(BalancePPORunnerCfg):
    experiment_name = "my_microduck_look_around"
    max_iterations = 1000


@configclass
class SquatPPORunnerCfg(BalancePPORunnerCfg):
    experiment_name = "my_microduck_squat"
    max_iterations = 1500
```

(`experiment_name` = `logs/rsl_rl/` 아래 폴더 이름. 결과가 섞이지 않게 분리.)

### C-4. 태스크 등록 (`__init__.py`)

```bash
code src/isaaclab_tutorial/tasks/velocity/config/microduck/__init__.py
```

**파일 맨 아래에 붙여넣기:**

```python
register_task("LookAround", "LookAroundEnvCfg", "LookAroundPPORunnerCfg")
register_task("Squat", "SquatEnvCfg", "SquatPPORunnerCfg")
```

🖥️ **[호스트 터미널 · ~/IsaacLabTutorial]** 등록 확인:

```bash
uv run isaaclab list_envs
```

✅ `Course-Microduck-LookAround-v0`, `Course-Microduck-Squat-v0` 가 보이면 성공.
❌ 에러가 나면 맨 아래 줄(예: `NameError`, `IndentationError`)을 보고 붙여넣은 위치/들여쓰기를 확인.

### C-5. LookAround 학습

빠른 확인 (2회, 1분):

```bash
uv run isaaclab train --task Course-Microduck-LookAround-v0 --rl_library rsl_rl --num_envs 64 --max_iterations 2 --seed 44 --checkpoint checkpoints/microduck/balance-head.pt --no-resume_optimizer_state agent.algorithm.learning_rate=0.0003
```

본 학습 (1000회 추가):

```bash
uv run isaaclab train --task Course-Microduck-LookAround-v0 --rl_library rsl_rl --num_envs 4096 --max_iterations 1000 --seed 44 --checkpoint checkpoints/microduck/balance-head.pt --no-resume_optimizer_state --run_name look_around agent.algorithm.learning_rate=0.0003
```

재생 (1.5~3초마다 머리가 새 방향을 보는지):

```bash
uv run --extra viser isaaclab play --task Course-Microduck-LookAround-v0 --rl_library rsl_rl --num_envs 4 --checkpoint latest --viz viser --real-time
```

✅ 성공 기준:
- TensorBoard `Episode_Reward/head_pose` 가 올라감 (처음엔 목표가 넓어져서 떨어졌다가 회복).
- 머리를 크게 돌려도 넘어지지 않음. 넘어지면 범위를 `(-0.2, 0.2)` 등으로 줄여 다시 학습 → 성공 후 넓히기 (= 수동 커리큘럼).

### C-6. Squat 학습

빠른 확인:

```bash
uv run isaaclab train --task Course-Microduck-Squat-v0 --rl_library rsl_rl --num_envs 64 --max_iterations 2 --seed 45 --checkpoint checkpoints/microduck/balance-head.pt --no-resume_optimizer_state agent.algorithm.learning_rate=0.0003
```

본 학습 (1500회 추가):

```bash
uv run isaaclab train --task Course-Microduck-Squat-v0 --rl_library rsl_rl --num_envs 4096 --max_iterations 1500 --seed 45 --checkpoint checkpoints/microduck/balance-head.pt --no-resume_optimizer_state --run_name squat agent.algorithm.learning_rate=0.0003
```

재생 (2~4초마다 높이가 바뀌며 무릎을 굽혔다 폄):

```bash
uv run --extra viser isaaclab play --task Course-Microduck-Squat-v0 --rl_library rsl_rl --num_envs 4 --checkpoint latest --viz viser --real-time
```

중립 명령에서 여전히 잘 서 있는지 회귀 검사 (평가 스크립트는 머리·몸 명령을 0으로 고정):

```bash
find logs/rsl_rl/my_microduck_squat -type f -name 'model_*.pt' | sort -V | tail -1
```

위에서 나온 경로를 `<경로>` 자리에 넣어 실행:

```bash
uv run python scripts/evaluate.py --task Course-Microduck-Squat-v0 --case stand --trials 16 --checkpoint <경로> --output results/squat-stand.json
```

✅ 성공 기준:
- TensorBoard `Episode_Reward/trunk_height` 가 꾸준히 상승.
- 재생에서 명령이 바뀔 때 몸통이 눈에 띄게 내려감 (최대 4 cm ≈ 다리 길이의 1/3).
- `results/squat-stand.json` 에서 16/16 완주.

### C-7. 잘 안 될 때 — 보상 튜닝 체크리스트
| 증상 | 원인 추정 | 손볼 곳 |
|---|---|---|
| 앉지 않고 그냥 서 있음 | 높이 보상이 다른 보상에 비해 약함 | `trunk_height` weight 3.0 → 5.0, 또는 std 0.01 → 0.02 (멀리서도 점수를 받게) |
| 앉다가 넘어짐 | 목표가 너무 깊음 / 학습 초기라 어려움 | 범위 `(-0.04, 0.0)` → `(-0.02, 0.0)` 으로 시작, 성공 후 넓히기 |
| 발이 미끄러지며 낮아짐 (다리 벌리기) | 높이만 보고 자세를 안 봄 | `still_xy` weight 1.0 → 2.0 |
| 덜덜 떨림 | 행동이 급변 | `action_rate` −0.1 → −0.3 |
| 머리가 숙여짐 | 머리 보상 약함 | `head_pose` weight 2.0 → 3.0 |

> **원칙:** 한 번에 **한 가지만** 바꾸고, **같은 seed**로 학습하고, **같은 평가**로 비교 (Part B-7의 교훈).
> 가중치를 바꾸는 가장 쉬운 방법은 `SquatEnvCfg.__post_init__` 안에 `self.rewards.trunk_height.weight = 5.0` 처럼 한 줄 추가하는 것 (LessSlip이 쓰는 방식과 같음).

### C-8. 다음 도전 아이디어 (난이도 순)
| 모션 | 힌트 |
|---|---|
| **인사(고개 숙이기)** | LookAround에서 `neck_pitch` 범위만 `(0.0, 0.6)`, 나머지 0 |
| **걸으면서 둘러보기** | `WalkEnvCfg` 상속 + `head_pose` 범위 확대 (걷기 커리큘럼이 이미 비슷한 걸 함) |
| **걸으면서 키 낮추기** | `WalkEnvCfg` 상속 + SquatRewardsCfg의 `trunk_height` 항을 걷기 보상에 추가 |
| **한 발 들고 서기** | `contact_forces` 센서로 왼발 공중 시간을 보상, 오른발은 접촉 유지 보상 → `feet_air_time_windowed` 코드 참고 |
| **앉기 ↔ 일어서기 / 넘어진 뒤 일어서기** | Pollen `microduck_rl`의 `SitStand`, `StandUp` 태스크가 참고 사례 (mjlab 기반이지만 보상 아이디어는 그대로 활용 가능) |

---

## D. 자주 막히는 곳
| 증상 | 해결 |
|---|---|
| `git lfs pull` 후에도 `.usd`/`.pt`가 몇 백 바이트 | `git lfs install --local` 후 다시 `git lfs pull` |
| `uv sync` 다운로드 타임아웃 | `UV_HTTP_TIMEOUT=600 UV_CONCURRENT_DOWNLOADS=2 uv sync --locked` |
| CUDA out of memory | `--num_envs` 를 절반씩 줄이기 (4096 → 2048 → 1024) |
| Viser 화면이 안 바뀜 | 브라우저 새로고침 (새 시뮬레이션마다 필요) |
| `--checkpoint latest` 가 엉뚱한 정책 | `find logs/rsl_rl/<실험이름> -name 'model_*.pt' \| sort -V` 로 정확한 경로 지정 |
| 첫 실행이 매우 느림 | GPU 커널 컴파일/셰이더 캐시 — 두 번째부터 빨라짐 |
| Isaac Sim 메뉴가 문서와 다름 | 코스는 6.2 기준. 5.x에서는 메뉴 위치가 다를 수 있음 → A-1처럼 6.2 별도 설치 |

## E. 실험 기록 템플릿 (매 학습마다 복사해서 채우기)
```
날짜:
태스크: Course-Microduck-____-v0
명령: uv run isaaclab train ...
seed / num_envs / max_iterations:
시작 체크포인트:
바꾼 것 (한 가지):
결과 체크포인트 경로:
평가 결과 (evaluate.py json 경로, 핵심 수치):
관찰 (영상에서 본 것):
다음에 해볼 것:
```

## F. 학습 순서 요약 (체크리스트)
- [ ] Step 0 PC 점검 (nvidia-smi, uv, git lfs)
- [ ] (선택) Part A: Isaac Sim 6.2 설치 → URDF import → 드라이브 보정 → 스탠드 위 자세 바꾸기
- [ ] B-1 IsaacLabTutorial 설치, `list_envs`, 테스트 3 passed
- [ ] B-3 zero/random/head 에이전트
- [ ] B-4 Balance: 빠른 테스트 → 미리 학습된 것 → evaluate 비교
- [ ] B-5 BalanceHead 이어 학습
- [ ] B-6 Walk: 미리 학습된 걷기 + 보행 검사
- [ ] B-7 LessSlip 비교 실험
- [ ] C-1~4 새 태스크 코드 추가, `list_envs`로 확인
- [ ] C-5 LookAround 학습·재생
- [ ] C-6 Squat 학습·재생·평가
- [ ] C-7 한 가지씩 튜닝하며 기록

## 참고 링크
- Isaac Sim 코스: https://docs.nvidia.com/learning/physical-ai/getting-started-with-isaac-sim/latest/index.html
- Isaac Lab MicroDuck 코스: https://docs.nvidia.com/learning/physical-ai/getting-started-with-isaac-lab/latest/train-a-microduck/index.html
- 코스 저장소(Isaac Sim): https://github.com/isaac-sim/Getting-Started-With-Isaac-Sim
- 코스 저장소(Isaac Lab): https://github.com/isaac-sim/IsaacLabTutorial
- Pollen MicroDuck RL (mjlab): https://github.com/pollen-robotics/microduck_rl
- 이전 노트: [microduck_isaac_sim_lab.md](microduck_isaac_sim_lab.md) (PhysX 변환 스크립트, 오류 해설)
