---
title: "컨테이너 이미지란 정확히 무엇인가: digest로 묶은 레이어와 설정"
date: 2026-12-17T21:23:12+09:00
draft: false
description: "컨테이너 이미지는 VM 디스크도, 파일 하나도 아닙니다. 파일 변경분을 담은 레이어와 실행 설정을 manifest로 묶고, 각 조각을 내용의 해시인 digest로 가리키는 불변의 꾸러미라는 정의를 pull 출력과 함께 정리합니다."
tags: ["container", "container-image", "oci", "docker", "layer"]
categories: ["DevOps"]
---

매일 `nginx:1.27` 같은 태그로 이미지를 받습니다. `docker pull`을 치면 레이어가 여러 줄로 따로 내려받아지고, 끝에 `Digest: sha256:...`가 찍힙니다. 그런데 이미지가 파일 하나인지, 왜 조각으로 나눠 받는지 물으면 답이 흐려집니다. [첫 글](/devops/what-is-a-container-really/)에서는 이미지를 OCI bundle의 `root` 자리에 들어가는 묶음이라고만 했습니다. 이 글은 그 묶음의 구성과, 조각들이 서로를 가리키는 방식, 그것이 컨테이너의 `/`가 되는 과정을 봅니다.

## 이미지는 디스크도, 파일 하나도 아닙니다

VM 디스크 이미지처럼 부팅 가능한 디스크를 떠올리면 출발부터 어긋납니다. VM은 자기 커널을 포함한 OS를 부팅하지만, 컨테이너는 호스트 커널을 같이 쓰는 프로세스라 부팅할 OS가 없습니다([첫 글](/devops/what-is-a-container-really/) 참고).

"파일 하나"도 아닙니다. OCI image spec은 이미지를 image manifest, 선택적인 image index, filesystem layer들, configuration으로 이루어진 것으로 정의합니다. 풀어 쓰면 이렇습니다. **컨테이너 이미지는 파일 변경분을 담은 레이어들과 실행 설정을 manifest로 묶고, 각 조각을 내용의 해시로 가리키는 불변의 꾸러미입니다.**

설정까지 담는 데는 이유가 있습니다. `docker run example.com/org/app:v1.0.0`처럼 이름 하나로 추가 인자 없이 실행하려면 명령, 인자, 환경 변수도 이미지에 들어 있어야 합니다. 레이어와 설정을 함께 담는 이 형식을 표준으로 정한 것이 OCI image spec입니다. OCI는 2015년 Docker, CoreOS 등이 출범시켰고, image spec은 도구 간 호환을 목표로 합니다. OCI의 manifest와 config는 각각 Docker의 manifest, image config와 거의 같은 구조입니다.

## manifest, config, layer가 각자 맡는 일

| 구성 요소 | 담는 것 | 가리키는 방식 |
|---|---|---|
| manifest | 이 이미지를 이루는 config 하나와 레이어 목록 | config와 각 레이어를 descriptor(`mediaType`, `digest`, `size`)로 가리킴 |
| config | 실행 설정(`Entrypoint`, `Cmd`, `Env`, `WorkingDir`, `User` 등), `architecture`, `os`, `rootfs.diff_ids` | `rootfs.diff_ids`에 레이어별 비압축 tar의 해시를 첫 레이어부터 순서대로 담음 |
| layer | 파일 추가, 수정, 삭제를 담은 changeset. tar이며 gzip이나 zstd로 압축할 수 있음 | 스스로는 아무것도 가리키지 않음. manifest가 digest로 가리킴 |

{{< figure src="image-structure.svg" alt="manifest 안의 config와 layers[0]~[2] descriptor가 각각 digest로 config와 레이어 tar를 가리키는 그림" caption="그림 1. manifest가 config와 레이어를 digest로 가리키는 구조 (개념도)" >}}

manifest는 목차입니다. 파일도 설정도 직접 담지 않습니다. 그래서 manifest만 받아 보면 어떤 레이어가 몇 개 필요한지는 알지만, 그 안의 파일은 아직 하나도 없습니다. 실행 설정은 config에만 있습니다. `Entrypoint`는 시작할 명령, `Cmd`는 그 기본 인자이고, 둘 다 기본값이라 컨테이너를 만들 때 바꿀 수 있습니다.

레이어를 그 시점 파일시스템의 스냅숏으로 생각하기 쉽지만, 레이어는 **변경분(changeset)** 입니다. 추가한 파일과 수정한 파일은 tar 안에 똑같이 들어갑니다. 삭제는 `.wh.` 뒤에 지울 대상의 이름을 붙인 빈 파일, whiteout으로 표현합니다. 예를 들어 base 레이어의 `file1`, `a/file2`, 디렉터리 `b`를 지우고 `file4`를 추가하면 다음 레이어에는 이런 항목이 들어갑니다.

{{< figure src="layer-whiteout.svg" alt="Layer 0의 file1, a/file2, b/를 Layer 1의 whiteout 파일이 가리고, 적용 결과 컨테이너의 / 에는 a/, c/file3, file4만 보이는 그림" caption="그림 2. whiteout이 아래 레이어의 파일을 가리는 과정 (개념도. OCI layer 명세의 예시)" >}}

디렉터리 아래를 통째로 가리는 `.wh..wh..opq`(opaque whiteout)도 있습니다. 그래서 명세는 레이어를 tar처럼 "푼다"고 하지 않고 "적용한다(apply)"고 씁니다. whiteout은 아래 레이어에만 작용하고, 적용 후에는 자신도 숨겨집니다.

이 정의에서 바로 나오는 결과가 있습니다. 아래 레이어의 큰 파일을 위 레이어에서 지워도 이미지 크기는 줄지 않습니다.

## 이름표는 태그, 주소는 digest

digest는 내용 바이트의 충돌 저항 해시이고, `sha256:` 뒤에 소문자 hex 64자가 붙은 꼴입니다. 내용이 같으면 digest가 같고, 한 바이트만 달라도 digest가 바뀝니다. manifest는 config와 레이어를 이 digest로 가리킵니다. 그래서 config의 한 글자만 바꿔도 config의 digest가 바뀌고, 그 값을 담은 manifest의 내용과 digest까지 따라 바뀝니다. 해시가 해시를 가리키며 이어지는 이 구조를 Merkle DAG라고 부릅니다. 명세가 manifest의 첫 번째 목표로 꼽는 content-addressable(내용 주소 기반) 이미지는 이 구조로 이루어집니다. config 변경을 기존 이미지 수정이 아니라 새 이미지를 만드는 일로 보는 것도 이 때문입니다.

Docker 문서의 pull 예시입니다. 레이어는 짧은 ID 한 줄로, 이미지는 끝의 `Digest:` 줄로 표시됩니다.

```bash
docker image pull debian
```

```text
Using default tag: latest
latest: Pulling from library/debian
e756f3fdd6a3: Pull complete
Digest: sha256:3f1d6c17773a45c97bd8f158d665c9709d7b29ed7917ac934086ad96f92e4510
Status: Downloaded newer image for debian:latest
docker.io/library/debian:latest
```

이 상태에서 레이어를 공유하는 `debian:trixie`를 받으면, 문서 설명대로 메타데이터만 받고 레이어는 받지 않습니다. 레이어를 digest로 가리키므로 공유 레이어는 한 번만 저장됩니다. 같은 base 이미지에서 출발한 이미지를 받을 때 일부 레이어 줄이 내려받기 없이 지나가던 장면이 이것입니다.

`nginx:1.27`의 `1.27`은 태그이고, 다시 pull하면 더 새 버전이 올 수 있습니다. **태그는 다른 내용을 가리키도록 바뀔 수 있고, digest는 내용에서 계산되므로 바뀌지 않습니다.** 그래서 `ubuntu@sha256:<digest>`처럼 digest로 받으면 버전이 고정되고, Dockerfile의 `FROM`에도 이렇게 쓸 수 있습니다.

{{< figure src="tag-digest.svg" alt="왼쪽은 태그 nginx:1.27이 새 manifest로 옮겨 가고 digest 참조는 이전 manifest에 고정된 그림, 오른쪽은 이미지 A와 B가 같은 digest의 base 레이어를 함께 가리키는 그림" caption="그림 3. 태그와 digest의 차이, 그리고 레이어 공유 (개념도. digest 값은 예시)" >}}

같은 레이어에 digest가 두 개처럼 보일 때도 있습니다. manifest의 레이어 digest는 실제로 전송되는 blob, 보통 gzip으로 압축된 tar의 해시입니다. config의 `rootfs.diff_ids`에 든 DiffID는 압축을 푼 tar의 해시입니다. 둘 다 같은 레이어를 가리키는 `sha256:` 값이라 헷갈리기 쉽지만, gzip으로 압축된 레이어라면 두 값은 다릅니다.

## 이미지가 컨테이너의 `/`가 되기까지

첫 글의 개념도 마지막 줄은 `root`, 즉 어느 디렉터리를 `/`로 보는가였습니다. 이미지를 OCI runtime bundle로 풀 때는 서로 독립적인 두 작업이 있습니다. 레이어들을 base부터 순서대로 적용해 루트 파일시스템을 만들면 그것이 `root` 자리에 들어갑니다. 그리고 image config를 runtime `config.json`으로 옮깁니다.

| image config | runtime `config.json` |
|---|---|
| `Env` | `process.env` |
| `WorkingDir` | `process.cwd` |
| `Entrypoint`, `Cmd` | `process.args` (`Cmd`를 `Entrypoint` 뒤에 붙임) |

`Entrypoint`가 레이어 속 어느 파일에 적혀 있다고 생각하기 쉽지만, 레이어에는 이런 설정이 없습니다. config에 있던 값이 이 변환을 거쳐 프로세스의 인자가 됩니다.

컨테이너를 만들면 읽기 전용 이미지 레이어 위에 쓰기 레이어가 얹히고, 실행 중의 변경은 모두 여기에 기록됩니다. 첫 글에서 본 그 레이어입니다. 변경이 이미지에 남지 않는 이유는 앞의 digest에 있습니다. 내용이 바뀌면 digest가 바뀌니, 이미지를 제자리에서 고치는 순간 그것은 같은 이미지가 아닙니다.

{{< figure src="image-to-container.svg" alt="위는 이미지의 레이어가 root 파일시스템으로, config가 config.json으로 바뀌는 그림, 아래는 컨테이너 A와 B가 읽기 전용 이미지 레이어를 공유하고 각자의 쓰기 레이어를 갖는 그림" caption="그림 4. 이미지가 runtime bundle과 컨테이너가 되는 과정 (개념도)" >}}

## 다시, 컨테이너 이미지란

컨테이너 이미지는 파일 변경분을 담은 레이어와 실행 설정을 manifest로 묶고, 각 조각을 digest로 가리키는 불변의 꾸러미입니다. 태그는 거기 붙인 이름표이고, 런타임은 레이어로 `/`를, config로 프로세스 설정을 만듭니다. 다음에는 레이어가 실제로 하나의 파일시스템으로 겹쳐지는 방식(overlayfs 같은 스토리지 드라이버)과 이미지를 주고받는 레지스트리를 볼 만합니다. 한 태그가 여러 아키텍처를 가리키게 하는 image index도 그다음 후보입니다.

## 참고 자료

- [OCI Image Format Specification (spec.md)](https://github.com/opencontainers/image-spec/blob/main/spec.md)
- [Image Manifest (manifest.md)](https://github.com/opencontainers/image-spec/blob/main/manifest.md)
- [Image Configuration (config.md)](https://github.com/opencontainers/image-spec/blob/main/config.md)
- [Image Layer Filesystem Changeset (layer.md)](https://github.com/opencontainers/image-spec/blob/main/layer.md)
- [Conversion to OCI Runtime Configuration (conversion.md)](https://github.com/opencontainers/image-spec/blob/main/conversion.md)
- [docker image pull (Docker docs)](https://docs.docker.com/reference/cli/docker/image/pull/)
