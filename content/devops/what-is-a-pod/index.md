---
title: "Pod란 정확히 무엇인가: 컨테이너가 실행되는 환경"
date: 2026-12-25T16:06:35+09:00
draft: false
description: "Pod는 컨테이너의 다른 이름도, 프로세스도 아닙니다. 함께 배치할 컨테이너들이 IP와 볼륨을 나눠 쓰며 실행되는 환경이라는 정의에서 출발해, 컨테이너 재시작과 Pod 교체가 어떻게 다른지 정리합니다."
tags: ["kubernetes", "pod", "container", "volume"]
categories: ["DevOps"]
---

Kubernetes에 컨테이너 하나만 띄워도 `kubectl get pod`에 나오는 것은 Pod입니다. 컨테이너만 따로 배포하는 방법은 없고, 하나짜리라도 늘 Pod 안에서 실행됩니다. 이미지도 컨테이너도 이미 있는데 왜 한 겹이 더 있는지는 막상 설명하기 어렵습니다. "Pod가 재시작됐다"고 말할 때 실제로 무엇이 다시 시작됐는지도 흐릿합니다. 이 글은 그 한 겹이 무엇이고 왜 필요한지를 다룹니다.

## 컨테이너만으로는 곤란한 경우

웹 서버가 로그를 파일로 남기고, 작은 수집기가 그 로그를 다른 저장소로 보낸다고 해 봅니다. Kubernetes의 전신인 Google의 Borg에서도 [이런 짝을 함께 실행하는 일](https://kubernetes.io/blog/2015/04/borg-predecessor-to-kubernetes/)이 흔했고, Pod는 그 경험에서 나왔습니다. 컨테이너만 가지고 이 둘을 배포하려면 선택지는 두 가지입니다.

먼저 한 이미지에 합치는 방법이 있습니다. 컨테이너 하나에 프로그램이 둘이니 둘을 띄우고 지켜볼 프로세스 관리자를 직접 넣어야 하고, 시그널과 종료 코드를 전달하는 일도 떠안습니다. 수집기가 죽어도 Kubernetes에는 컨테이너 하나만 보이므로 안에서 무슨 일이 났는지 알기 어렵습니다. 수집기 버전만 올리고 싶어도 웹 서버 이미지까지 다시 빌드해 배포해야 합니다.

그래서 컨테이너를 둘로 나눠 각각 배포하면 이번에는 위치가 문제입니다. 수집기는 웹 서버가 남긴 파일을 읽어야 하는데, 둘이 같은 노드에 놓인다는 보장이 없습니다.

그렇다면 배치 규칙으로 같은 노드에 모으기만 하면 되지 않을까요. 초기 Kubernetes 문서는 이 대안도 검토했습니다. 가까이 놓을 수는 있어도 자원을 함께 쓰고, 생사를 같이하고, 하나로 관리하는 이점은 대부분 얻지 못한다는 것이 결론이었습니다.

Kubernetes는 컨테이너를 나눈 채로 두고, **묶음 자체를 배포와 [스케줄링의 최소 단위](https://kubernetes.io/blog/2015/06/the-distributed-system-toolkit-patterns/)로 삼았습니다.** 이미지는 따로 빌드하고 버전도 따로 올리되, 노드에 놓일 때는 항상 함께 놓입니다.

{{< figure src="three-ways-to-deploy.svg" alt="위는 한 컨테이너에 웹 서버와 로그 수집기를 합쳐 버전과 배포를 나눌 수 없는 그림, 가운데는 두 컨테이너가 노드 A와 노드 B에 따로 놓여 같은 노드라는 보장이 없는 그림, 아래는 한 노드의 Pod 안에 두 컨테이너가 나뉜 채 함께 놓인 그림" caption="그림 1. 웹 서버와 로그 수집기를 배포하는 세 가지 방식 (개념도)" >}}

## Pod는 컨테이너가 실행되는 환경입니다

Pod를 "컨테이너 여러 개"로 기억하기 쉽지만, 가장 흔한 것은 컨테이너 하나짜리 Pod입니다. 개수는 Pod의 본질이 아닙니다. **Pod는 프로세스가 아니라 컨테이너를 실행하는 환경입니다.** Kubernetes가 만들고 관리하는 가장 작은 배포 단위이기도 합니다.

[컨테이너 글](/devops/what-is-a-container-really/)에서 컨테이너는 격리와 제한이 걸린 프로세스라고 했습니다. 실제로 CPU를 쓰며 도는 것은 그 프로세스이고, Pod는 같은 격리 재료로 만든 바깥 환경입니다. 안에서 도는 프로세스가 끝났다고 환경까지 없어지지는 않습니다.

{{< figure src="pod-as-environment.svg" alt="노드 하나 안에 컨테이너가 1개인 Pod와 웹 서버, 로그 수집기 컨테이너가 2개인 Pod가 있고, Pod는 환경, 컨테이너 안은 프로세스로 표시된 그림" caption="그림 2. 노드, Pod, 컨테이너의 포함 관계 (개념도)" >}}

그러면 어떤 컨테이너를 한 Pod에 묶을까요. 공식 문서는 서로 강하게 결합되어 자원을 나눠 써야 할 때만 묶으라고 합니다. 웹 서버와 수집기는 같은 로그 파일을 나눠 써야 하니 이 기준에 들어맞습니다. 처리량을 늘리려고 한 Pod에 같은 컨테이너를 더 넣지도 않습니다. 그때는 Pod 수를 늘립니다.

묶을 상대가 없는 컨테이너까지 Pod로 감싸는 데도 이유가 있습니다. Borg에서는 묶음에 해당하는 alloc 안에서도, 밖에서도 컨테이너를 실행할 수 있었는데, 이 자유가 오히려 많은 불편을 낳았습니다. Kubernetes는 예외를 없앴습니다. 컨테이너가 하나든 셋이든 관리 대상은 언제나 Pod입니다.

## 함께 쓰는 것과 따로 갖는 것

같은 Pod에 있다고 모든 것을 함께 쓰지는 않습니다.

| 항목 | 함께 쓰는가 | 어떻게 |
|---|---|---|
| IP와 포트 공간 | 함께 씀 | 같은 Pod에 있으면 저절로 |
| 볼륨 | 조건부로 함께 씀 | Pod에 선언하고, 마운트한 컨테이너끼리 |
| 이미지 | 따로 가짐 | 컨테이너마다 `image`를 지정 |
| 루트 파일시스템 | 따로 가짐 | 각자의 이미지 내용으로 시작 |

IP는 컨테이너가 아니라 Pod마다 받습니다. 컨테이너들이 network namespace를 공유하므로 따로 설정할 것이 없습니다.

헷갈리는 쪽은 파일입니다. 같은 Pod니까 웹 서버가 `/var/log`에 쓴 파일이 수집기에도 보일 것 같지만, 보이지 않습니다. [이미지가 컨테이너의 `/`가 되는 과정](/devops/what-is-a-container-image/)은 컨테이너마다 따로 일어나고, 두 컨테이너의 `/var/log`는 이름만 같은 다른 디렉터리입니다.

로그를 넘기려면 볼륨이 필요합니다. `spec.volumes`에 볼륨을 선언하고, 웹 서버와 수집기 양쪽의 `volumeMounts`에 그 볼륨을 적습니다. 선언만 하고 한쪽에 마운트를 빠뜨리면 그 컨테이너에는 볼륨이 보이지 않습니다. 마운트 경로는 서로 달라도 됩니다. 웹 서버에는 `/var/log/nginx`, 수집기에는 `/logs`로 붙여도 두 경로는 같은 볼륨을 가리킵니다.

## 컨테이너 재시작과 Pod 교체는 다릅니다

"Pod가 재시작됐다"는 말은 서로 다른 두 사건을 뭉뚱그립니다. 하나는 Pod 안의 컨테이너가 다시 시작된 것이고, 다른 하나는 Pod가 새 Pod로 바뀐 것입니다.

컨테이너가 죽으면 그 노드의 kubelet이 `restartPolicy`에 따라 같은 Pod 안에 컨테이너를 다시 만듭니다. 기본값은 `Always`입니다. Pod는 그대로이니 이름도 UID도 같습니다. 새 컨테이너는 깨끗한 상태로 시작하므로 이전 컨테이너가 자기 파일시스템에 쓴 내용은 사라지지만, 볼륨의 데이터는 남습니다.

IP도 그대로입니다. 네트워크 설정이 앱 컨테이너가 아니라 Pod라는 환경에 속하기 때문입니다. 다만 리눅스의 namespace는 따로 붙잡아 두지 않으면 [안의 마지막 프로세스가 끝날 때 함께 사라집니다](https://man7.org/linux/man-pages/man7/namespaces.7.html). 그래서 앱과 별개인 pause 컨테이너를 먼저 띄워 Pod의 namespace를 붙잡아 둡니다. 런타임에 따라서는 이 컨테이너를 생략하고 다른 방법을 쓰기도 하지만, 앱 컨테이너가 죽었다 살아나도 네트워크 설정을 잃지 않는다는 점은 같습니다.

{{< figure src="restart-vs-replace.svg" alt="위는 UID와 IP가 그대로인 같은 Pod 안에서 앱 컨테이너만 새것으로 바뀌고 pause 컨테이너와 볼륨은 남는 그림, 아래는 이전 Pod가 사라지고 UID와 IP가 B인 새 Pod가 생기며 컨테이너와 emptyDir도 모두 새것이 되는 그림" caption="그림 3. 컨테이너 재시작과 Pod 교체의 전후 비교 (개념도. pause 컨테이너를 쓰는 런타임 기준, A와 B는 구별을 위한 예시 표기)" >}}

교체는 환경이 통째로 바뀌는 일입니다. 노드가 죽었다고 해서 그 위의 Pod가 다른 노드로 옮겨 가지는 않습니다. Deployment 같은 컨트롤러가 거의 같은 내용으로 새 Pod를 만들 뿐입니다. 겉모습이 닮았어도 UID가 다른 별개의 Pod이고, 같은 노드에 놓인다는 보장도 없습니다. [IP는 새로 할당받으므로](https://kubernetes.io/docs/tutorials/services/connect-applications-service/) 이전과 같으리라 기대할 수 없습니다. Pod와 수명을 같이하는 `emptyDir` 볼륨도 이전 Pod와 함께 지워집니다.

두 사건은 `kubectl get pod`에서 구별됩니다. 이름이 그대로이고 `AGE`도 이어지는데 `RESTARTS`만 올랐다면 **컨테이너가 재시작된 것**입니다. Deployment에서 있던 Pod가 사라지고 못 보던 이름의 Pod가 `RESTARTS` 0으로 떠 있다면 **Pod가 교체된 것**입니다. `-o wide`를 붙이면 IP와 노드까지 볼 수 있습니다.

## 정리

Pod는 컨테이너가 실행되는 환경입니다. 긴밀하게 협력하는 프로그램을 한 이미지에 합치면 따로 관리할 수 없고, 흩어 놓으면 함께 있다는 보장이 없습니다. 그래서 Kubernetes는 컨테이너를 나눈 채 하나의 환경에 담아 함께 배치하고, 컨테이너가 하나뿐일 때도 같은 방식을 씁니다. 이 환경에서 IP는 저절로 공유되고 볼륨은 마운트한 컨테이너끼리 공유되며, 이미지와 파일시스템은 각자의 것으로 남습니다.

환경과 그 안의 프로세스를 나눠 보면 재시작과 교체도 갈립니다. 안의 컨테이너만 새로 뜨면 환경에 속한 IP와 볼륨은 남습니다. Pod가 교체되면 UID부터 다른 Pod이고, IP도 새로 받습니다. 새 Pod를 만들어 내는 컨트롤러는 이어서 볼 만한 주제입니다.

## 참고 자료

- [Pods (kubernetes.io)](https://kubernetes.io/docs/concepts/workloads/pods/)
- [Pod Lifecycle (kubernetes.io)](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/)
- [Windows containers in Kubernetes: Pause container (kubernetes.io)](https://kubernetes.io/docs/concepts/windows/intro/#pause-container)
- [Pods, Kubernetes v1.16 문서 (GitHub)](https://github.com/kubernetes/website/blob/release-1.16/content/en/docs/concepts/workloads/pods/pod.md)
- [Borg, Omega, and Kubernetes (PDF)](https://static.googleusercontent.com/media/research.google.com/en//pubs/archive/44843.pdf)
- [Volumes (kubernetes.io)](https://kubernetes.io/docs/concepts/storage/volumes/)
