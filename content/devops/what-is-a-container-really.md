---
title: "컨테이너란 정확히 무엇인가: 격리와 제한이 걸린 프로세스"
date: 2026-12-14T21:37:56+09:00
draft: false
description: "컨테이너는 가벼운 VM도, Docker만의 물건도 아닙니다. 커널이 namespace로 보이는 범위를, cgroup으로 쓸 수 있는 자원을 제한한 평범한 리눅스 프로세스라는 정의를 실무 장면과 함께 정리합니다."
tags: ["container", "linux", "namespace", "cgroup", "kubernetes"]
categories: ["DevOps"]
---

매일 `docker run`과 `kubectl apply`로 컨테이너를 띄웁니다. 그런데 컨테이너가 정확히 무엇이냐는 질문을 받으면 "가벼운 VM"이나 "이미지를 실행한 것"에서 말이 멈춥니다. 그 답으로는 노드에서 `ps`를 쳤을 때 컨테이너 프로세스가 그대로 보이는 이유도, 컨테이너 안에서 `uname -r`을 치면 호스트와 같은 커널 버전이 나오는 이유도 설명되지 않습니다. 이 글은 컨테이너의 정의를 하나 세우고, 이런 현상이 그 정의의 어느 부분에서 나오는지 이어 봅니다.

## 컨테이너는 격리와 제한이 걸린 프로세스입니다

흔한 답들은 조금씩 어긋나 있습니다. 컨테이너에는 부팅하는 OS가 없으니 "가벼운 VM"이 아닙니다. "이미지를 실행한 것"은 재료만 말할 뿐 무엇이 실행되는지는 말하지 않습니다. Docker만의 기술도 아닙니다.

공식 정의는 의외로 건조합니다. Docker 문서는 컨테이너를 컴퓨터 위에서 격리되어 실행되는 평범한 프로세스라고 적습니다. OCI 런타임 명세의 용어집은 "설정 가능한 격리와 자원 제한을 갖춘, 프로세스를 실행하는 환경"이라고 정의합니다. 표현은 달라도 두 문장이 가리키는 것은 같습니다. **컨테이너는 커널이 격리와 자원 제한을 걸어 둔 평범한 리눅스 프로세스입니다.**

격리와 제한을 실제로 만드는 것은 커널의 namespace와 cgroup입니다. Docker 보안 문서도 `docker run`이 그 컨테이너용 namespace와 control group 세트를 만든다고 설명합니다. 커널이 내주는 것은 이런 기능들이고, 컨테이너는 그 기능을 한 프로세스에 묶어 건 결과입니다. Docker와 Kubernetes는 이 설정을 이미지와 함께 대신 만들어 주는 도구입니다. Docker가 깔려 있지 않은 Kubernetes 노드에서도 Pod의 컨테이너가 똑같이 도는 이유가 여기 있습니다.

나누기와 제한하기라는 두 갈래는 일찍부터 있었습니다. FreeBSD의 jail은 한 머신을 나눠 쓰는 호스팅 고객들이 서로를 건드리지 못하게 가두는 장치였고, Sun은 자원 관리까지 갖춘 zone을 container라고 불렀습니다. 나누기만으로는 한 고객이 메모리를 다 써 버리는 것을 막지 못합니다. 리눅스에서 그 두 갈래를 맡는 것이 namespace와 cgroup입니다.

## 무엇이 보이는가, 얼마나 쓸 수 있는가

namespace(이름 공간)는 프로세스가 보는 시스템 자원의 범위를 따로 떼어 줍니다. 리눅스에는 8종이 있습니다.

| namespace | 격리하는 것 |
|---|---|
| Cgroup | cgroup 루트 디렉터리 |
| IPC | System V IPC, POSIX 메시지 큐 |
| Network | 네트워크 장치, 스택, 포트 등 |
| Mount | 마운트 지점 |
| PID | 프로세스 ID |
| Time | boot, monotonic 시계 |
| User | 사용자 ID, 그룹 ID |
| UTS | 호스트명, NIS 도메인명 |

실무에서 자주 부딪히는 것은 PID와 Network입니다. PID namespace 때문에 컨테이너 안에서는 자기 프로세스만 보이고, Network namespace 때문에 컨테이너마다 IP와 포트가 따로 생깁니다.

cgroup(control group)은 프로세스를 계층적 그룹으로 묶어 자원 사용을 제한하고 모니터링하는 커널 기능입니다. 예를 들어 memory 컨트롤러의 `memory.max`는 그 그룹이 쓸 수 있는 메모리의 하드 제한입니다.

둘을 모두 "격리"로 뭉뚱그리면 헷갈리기 시작합니다. **namespace는 보이는 범위를 바꿀 뿐 자원을 막지 않고, cgroup은 쓰는 양을 막을 뿐 보이는 범위를 바꾸지 않습니다.** 그리고 Docker 컨테이너에는 기본적으로 자원 제한이 없습니다. 컨테이너로 띄웠다고 메모리가 저절로 묶이지는 않습니다.

```text
[개념도]
평범한 리눅스 프로세스 하나
 ├─ namespace : 무엇이 보이는가     (프로세스 목록, 네트워크, 마운트, 호스트명 ...)
 ├─ cgroup    : 얼마나 쓸 수 있는가 (memory.max, cpu.max ...)
 └─ root      : 어느 디렉터리를 / 로 보는가 (이미지 내용)
```

그림의 마지막 줄은 루트 파일시스템입니다. OCI bundle에서 `root`가 가리키는 디렉터리가 이 프로세스의 `/`로 보이고, 이미지 내용이 들어가는 자리가 여기입니다. 이 밖에 Docker는 root 권한을 쪼갠 capability를 제한된 세트로만 주는 보안 장치를 덧붙입니다.

## VM, 이미지와는 무엇이 다른가

| | 컨테이너 | VM | 이미지 |
|---|---|---|---|
| 정체 | 실행 중인 프로세스 | 자체 커널을 포함한 OS를 부팅한 가상 컴퓨터 | 컨테이너 시작에 필요한 파일과 설정의 묶음 |
| 커널 | 호스트 커널을 공유 | 자기 커널 | 해당 없음 |
| 격리 경계 | 공유 커널(namespace로 격리, cgroup으로 제한) | 하이퍼바이저(VM마다 별도 커널) | 해당 없음 |
| 이미지 대비 변경 | 쓰기는 컨테이너의 얇은 쓰기 레이어로 | 해당 없음 | 불변 |

VM과 갈리는 지점은 커널입니다. 컨테이너는 여전히 프로세스라서 한 머신의 모든 컨테이너가 그 머신의 커널을 같이 씁니다. 부팅할 OS가 없으니 빨리 뜨고, 대신 격리는 VM이 더 강합니다. 그럼 macOS에서 리눅스 컨테이너는 어떻게 돌까요. Docker Desktop이 작은 리눅스 VM을 띄우고 그 안에서 돌립니다. 같이 쓸 리눅스 커널이 macOS에는 없기 때문입니다.

이미지와 컨테이너는 실행 파일과 프로세스의 관계에 빗댈 수 있습니다. 한 이미지로 컨테이너를 여러 개 띄울 수 있고, 이미지는 바뀌지 않습니다. 컨테이너 안에서 고친 파일은 그 컨테이너의 쓰기 레이어에만 남고, 같은 이미지로 새로 띄운 컨테이너에는 없습니다.

## 실무에서 보던 장면을 정의로 다시 읽기

노드에서 `ps`를 치면 컨테이너 안 프로세스가 목록에 그대로 나옵니다. 컨테이너도 호스트의 프로세스이기 때문입니다. 다만 번호는 컨테이너 안에서 보던 것과 다르고, 이 차이는 PID namespace에서 옵니다. 새 PID namespace의 첫 프로세스는 그 안에서 PID 1이 되고, 프로세스는 PID namespace 계층의 층마다 PID를 하나씩 가집니다. 안에서 1인 프로세스와 호스트에서 다른 번호로 보이는 프로세스는 같은 프로세스입니다. unshare man page에 있는 root 실행 예제는 새 PID namespace 안에서 자기 자신이 1로 보이는 것을 보여 줍니다.

```bash
unshare --fork --pid --mount-proc readlink /proc/self
```

```text
1
```

컨테이너 안에서 `uname -r`을 치면 호스트와 같은 커널 버전이 나옵니다. 컨테이너는 커널을 따로 갖지 않습니다. UTS namespace로 호스트명은 바꿀 수 있어도 커널 릴리스는 격리 대상이 아닙니다. Docker Desktop에서는 VM의 리눅스 커널이 보입니다.

Pod 안 컨테이너끼리 `localhost`로 통하는 것은 모든 컨테이너가 IP와 포트를 포함한 network namespace 하나를 같이 쓰기 때문입니다. 그래서 같은 Pod의 두 컨테이너는 같은 포트를 열 수 없습니다. Kubernetes 문서도 Pod의 공유 컨텍스트를 namespace, cgroup 같은 컨테이너 격리 재료로 설명합니다. Pod는 새 격리 단위가 아니라 같은 재료로 만든 묶음입니다.

## 다시, 컨테이너란

컨테이너는 커널이 namespace로 보이는 범위를, cgroup으로 쓸 수 있는 양을 정해 둔 평범한 리눅스 프로세스입니다. Docker와 Kubernetes는 그 설정을 이미지와 함께 대신 만들어 주는 도구입니다. 다음에는 이 설정을 실제로 만드는 런타임의 호출 경로(docker → containerd → runc, CRI)와, chroot와 jail에서 namespace·cgroup으로 이어진 기원을 이어서 볼 만합니다.

## 참고 자료

- [What is a container? (Docker docs)](https://docs.docker.com/get-started/docker-concepts/the-basics/what-is-a-container/)
- [OCI runtime-spec glossary.md](https://github.com/opencontainers/runtime-spec/blob/main/glossary.md)
- [namespaces(7)](https://man7.org/linux/man-pages/man7/namespaces.7.html)
- [Control Group v2 (kernel.org)](https://docs.kernel.org/admin-guide/cgroup-v2.html)
- [Pods (kubernetes.io)](https://kubernetes.io/docs/concepts/workloads/pods/)
