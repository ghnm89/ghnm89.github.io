# 주제 후보 (backlog)

주제 기획자가 여기서 다음 글의 주제를 고른다.
- 형식: `- [ ] [메뉴] 주제 — 메모`
- 위에 있을수록 우선순위가 높다.
- 선정되면 주제 기획자가 `[ ]`를 `[선정 YYYY-MM-DD]`로 바꾼다. 발행되면 운영자가 줄을 지우고 `published.md`에 옮긴다.
- 폐기된 글은 `[보류: 사유]`로 표시해 둔다.
- 운영자(사람)는 언제든 이 목록을 고치거나 순서를 바꿀 수 있다.

## DevOps

### 장애 진단
- [ ] [devops] Kubernetes CrashLoopBackOff 원인별 진단 순서 — 종료 코드, describe, logs --previous
- [ ] [devops] ImagePullBackOff / ErrImagePull 해결 — 레지스트리 인증, 태그, 네트워크
- [ ] [devops] Pod가 Pending에서 안 넘어갈 때 — 리소스 부족, nodeSelector/taint, PVC
- [ ] [devops] OOMKilled 진단과 메모리 limit 설정 — requests/limits, JVM 힙
- [ ] [devops] Kubernetes Service에 접속이 안 될 때 확인 순서 — selector, endpoints, port/targetPort
- [ ] [devops] 노드가 NotReady일 때 확인할 것 — kubelet, 디스크 압박, 네트워크

### 컨테이너
- [보류: 2026-12-13 초안 폐기, 개념 글보다 앞서 나가 의도와 다름. '컨테이너란 무엇인가' 글 다음 후속으로 적합] [devops] docker run부터 runc까지, 컨테이너 생성 경로 — dockerd/containerd/shim/runc, CRI, dockershim
- [ ] [devops] Dockerfile 이미지 크기 줄이기 — 멀티 스테이지, 베이스 이미지, 레이어 캐시
- [ ] [devops] 컨테이너 CPU/메모리 사용량 확인 명령어 — docker stats, kubectl top, cgroup
- [ ] [devops] Docker 빌드 캐시가 안 먹을 때 — 레이어 순서, .dockerignore
- [ ] [devops] 컨테이너 안에서 PID 1과 시그널 처리 — SIGTERM, tini, exec form

### Kubernetes 운영
- [ ] [devops] liveness / readiness / startup probe 제대로 설정하기
- [ ] [devops] requests와 limits, QoS 클래스 정리
- [ ] [devops] kubectl 실무 필수 옵션 모음 — -o jsonpath, --sort-by, -w, --field-selector
- [ ] [devops] Deployment 롤링 업데이트와 롤백 — maxSurge, maxUnavailable, rollout undo
- [ ] [devops] ConfigMap/Secret 변경이 Pod에 반영되지 않을 때

### CI/CD · 관측
- [ ] [devops] GitHub Actions 캐시로 빌드 시간 줄이기
- [ ] [devops] GitHub Actions에서 Docker 이미지 빌드하고 레지스트리에 푸시하기
- [ ] [devops] Prometheus 쿼리(PromQL) 입문 — rate, sum by, 자주 쓰는 패턴
- [ ] [devops] 로그 레벨과 구조화 로그 실무 기준
