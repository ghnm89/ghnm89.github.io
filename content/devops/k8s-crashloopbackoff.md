---
title: "Kubernetes CrashLoopBackOff, 원인별로 5분 안에 진단하기"
date: 2026-12-13T21:00:00+09:00
draft: false
description: "CrashLoopBackOff는 에러가 아니라 '계속 죽는다'는 상태일 뿐이다. 종료 코드와 이벤트로 원인을 좁혀가는 순서를 정리한다."
tags: ["kubernetes", "kubectl", "troubleshooting", "crashloopbackoff"]
categories: ["DevOps"]
---

`kubectl get pods`를 쳤는데 `STATUS`에 `CrashLoopBackOff`가 떠 있으면 일단 당황하게 된다.
그런데 CrashLoopBackOff는 **원인이 아니라 증상**이다. "컨테이너가 시작했다가 죽기를 반복하고 있어서, kubelet이 재시작 간격을 늘려가며 기다리는 중"이라는 뜻일 뿐이다.

그래서 진단의 핵심은 하나다. **컨테이너가 왜 죽었는지**를 찾는 것.
이 글은 그 이유를 빠르게 좁혀가는 순서를 정리한다.

## 0. CrashLoopBackOff가 정확히 뭔가

Pod의 `restartPolicy`가 `Always`(Deployment의 기본값)이면, 컨테이너가 종료될 때마다 kubelet이 다시 띄운다.
계속 죽으면 재시작 사이에 대기 시간(back-off)을 두는데, 이 시간이 **10초 → 20초 → 40초 …** 식으로 두 배씩 늘어나 **최대 5분**까지 간다.
컨테이너가 10분 동안 문제없이 실행되면 이 대기 시간은 초기화된다.

즉 `CrashLoopBackOff` 상태인 동안 Pod는 "다음 재시작을 기다리는 중"이고, 그 사이에 우리가 확인할 것은 **직전에 죽은 컨테이너의 기록**이다.

## 1. 재시작 횟수부터 확인

```bash
kubectl get pods -n <namespace>
```

```text
NAME                     READY   STATUS             RESTARTS      AGE
api-7c9d8f6b5d-x2k4p     0/1     CrashLoopBackOff   6 (2m ago)    9m
```

`RESTARTS`가 계속 올라가고 있다면 CrashLoopBackOff가 맞다.
Pod가 여러 개라면 전부 같은 상태인지, 특정 노드의 Pod만 그런지도 같이 본다. 특정 노드에서만 죽는다면 애플리케이션보다 노드 쪽을 의심해야 한다.

```bash
kubectl get pods -n <namespace> -o wide
```

## 2. describe로 종료 이유와 종료 코드 보기

가장 많은 정보가 나오는 명령이다.

```bash
kubectl describe pod <pod> -n <namespace>
```

출력에서 볼 곳은 두 군데다.

**① 컨테이너의 `Last State`**

```text
    State:          Waiting
      Reason:       CrashLoopBackOff
    Last State:     Terminated
      Reason:       OOMKilled
      Exit Code:    137
```

`State`는 지금 상태(대기 중)이고, 진짜 단서는 **`Last State`**, 즉 직전에 죽었을 때의 기록이다.
`Reason`과 `Exit Code`로 원인의 큰 방향이 정해진다. (아래 3번 표 참고)

**② 맨 아래 `Events`**

```text
Events:
  Type     Reason     Message
  ----     ------     -------
  Warning  Unhealthy  Liveness probe failed: HTTP probe failed with statuscode: 503
  Normal   Killing    Container api failed liveness probe, will be restarted
  Warning  BackOff    Back-off restarting failed container
```

여기에 `Liveness probe failed`가 보인다면 애플리케이션이 스스로 죽은 게 아니라 **kubelet이 죽인 것**이다.

`Last State`만 따로 뽑아보고 싶다면 이렇게 해도 된다.

```bash
kubectl get pod <pod> -n <namespace> \
  -o jsonpath='{range .status.containerStatuses[*]}{.name}{"\t"}{.lastState.terminated.reason}{"\t"}{.lastState.terminated.exitCode}{"\n"}{end}'
```

## 3. 종료 코드로 원인 좁히기

| Exit Code | 의미 | 흔한 원인 |
|---|---|---|
| `0` | 정상 종료 | 프로세스가 할 일을 끝내고 그냥 끝남. 서버가 포그라운드로 안 떠 있음 |
| `1` | 애플리케이션 에러 | 설정 누락, DB 연결 실패, 예외로 인한 종료 |
| `126` | 실행 권한 없음 | 엔트리포인트 스크립트에 실행 권한(`chmod +x`)이 없음 |
| `127` | 명령을 찾을 수 없음 | `command`/`args` 오타, 이미지에 해당 바이너리가 없음 |
| `137` | SIGKILL로 강제 종료 | **OOMKilled**(메모리 limit 초과), liveness probe 실패 후 종료 |
| `139` | SIGSEGV | 세그멘테이션 폴트. 네이티브 라이브러리나 아키텍처 불일치 |
| `143` | SIGTERM으로 종료 | 종료 신호를 받고 정상적으로 내려감. probe 실패 후 종료 등 |

128보다 큰 값은 `128 + 시그널 번호`다. 137은 128 + 9(SIGKILL), 143은 128 + 15(SIGTERM)이다.

## 4. 직전 컨테이너의 로그 보기

종료 코드가 `1`처럼 애플리케이션 문제를 가리키면 로그를 본다.
이때 **`--previous`를 꼭 붙여야 한다.** 그냥 `kubectl logs`를 치면 막 재시작한(혹은 대기 중인) 컨테이너의 로그를 보여줘서 비어 있는 경우가 많다.

```bash
kubectl logs <pod> -n <namespace> --previous
```

컨테이너가 여러 개인 Pod라면 `-c <container>`로 지정한다.

```bash
kubectl logs <pod> -n <namespace> -c <container> --previous
```

로그 마지막 몇 줄에 `connection refused`, `no such file or directory`, `environment variable ... not set` 같은 메시지가 있으면 원인을 거의 찾은 셈이다.

## 5. 원인별 해결 방향

### OOMKilled (137 + Reason: OOMKilled)

컨테이너가 `resources.limits.memory`를 넘어서 커널에 의해 종료된 경우다.

- 현재 limit 확인: `kubectl get pod <pod> -o jsonpath='{.spec.containers[*].resources}'`
- 실제 사용량 확인: `kubectl top pod <pod>` (metrics-server 필요)
- JVM 같은 런타임은 힙 크기가 컨테이너 limit에 맞게 잡혀 있는지 확인한다.

limit을 늘리는 것은 임시방편일 수 있다. 사용량이 시간이 지날수록 계속 늘어난다면 메모리 누수를 의심한다.

### Liveness probe 실패 (Events에 Liveness probe failed)

애플리케이션이 뜨는 데 시간이 오래 걸리는데 probe가 너무 일찍 검사를 시작하는 경우가 가장 흔하다.

- 시작이 느린 앱이면 `startupProbe`를 추가해서, 시작이 끝나기 전에는 liveness 검사를 하지 않게 한다.
- probe의 경로·포트가 실제 앱과 맞는지 확인한다.
- liveness probe가 DB 같은 외부 의존성까지 검사하면, DB 장애 때 앱이 전부 재시작되는 연쇄 장애가 날 수 있다. liveness는 "프로세스가 살아 있는지"만 보는 게 안전하다.

### 설정 누락 (Exit Code 1, 로그에 설정 관련 에러)

- 참조하는 ConfigMap·Secret이 해당 네임스페이스에 실제로 있는지: `kubectl get configmap,secret -n <namespace>`
- 환경 변수가 의도대로 들어갔는지: Deployment의 `env`, `envFrom` 확인
- 접속 대상(DB, 외부 API)의 주소와 포트가 맞는지

### 명령 문제 (Exit Code 126, 127, 또는 0)

- `command`/`args`가 이미지의 `ENTRYPOINT`/`CMD`를 덮어쓰고 있지 않은지 확인한다.
- Exit Code 0으로 계속 재시작된다면, 프로세스가 백그라운드로 떠서 메인 프로세스가 바로 끝나는 구조일 가능성이 높다. 서버는 **포그라운드로** 실행되어야 한다.
- 한 번만 실행하고 끝나는 작업이라면 Deployment가 아니라 **Job**으로 만드는 게 맞다.

## 6. 바로 죽어서 안을 들여다볼 수 없을 때

컨테이너가 뜨자마자 죽어서 `kubectl exec`로 들어갈 틈이 없다면, **명령만 바꾼 복사본 Pod**를 만들어 들어가 볼 수 있다.

```bash
kubectl debug <pod> -n <namespace> -it \
  --copy-to=<pod>-debug \
  --container=<container> \
  -- sh
```

원래 Pod는 그대로 두고, 같은 설정에 시작 명령만 `sh`로 바꾼 Pod가 새로 생긴다.
그 안에서 설정 파일 경로, 환경 변수, 실행 파일 권한을 직접 확인한 뒤 원래 시작 명령을 손으로 실행해 보면 어디서 실패하는지 바로 보인다.
확인이 끝나면 복사본은 지운다.

```bash
kubectl delete pod <pod>-debug -n <namespace>
```

## 정리: 진단 순서 체크리스트

1. `kubectl get pods` — RESTARTS가 올라가는지, 특정 노드에만 몰리는지
2. `kubectl describe pod` — **Last State의 Reason·Exit Code**, 그리고 **Events**
3. 종료 코드로 방향 잡기 — 137이면 메모리나 probe, 1이면 애플리케이션, 126·127이면 명령
4. `kubectl logs --previous` — 직전 컨테이너의 마지막 로그
5. 그래도 모르겠으면 `kubectl debug --copy-to`로 들어가서 직접 실행

CrashLoopBackOff 자체를 검색하기보다, **describe의 Last State와 Events를 먼저 읽는 습관**이 진단 시간을 가장 많이 줄여준다.
