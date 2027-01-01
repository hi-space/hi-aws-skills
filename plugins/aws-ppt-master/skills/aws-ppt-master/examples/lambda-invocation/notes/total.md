# 01_표지

AWS Lambda에서 event가 함수에 도착하는 방법과, 함수를 실행하는 환경 안에서 일어나는 일을 그림으로 설명합니다. 배경의 장면은 3쪽에서 다시 나옵니다.

[참고: 읽지 않음]
배경 장면은 이 예제를 위해 만든 3D 렌더링입니다.

---

# 02_호출_방식_세_가지

동기 호출에서는 호출한 쪽이 함수의 응답을 기다립니다. 비동기 호출에서는 Lambda가 event를 자기 queue에 넣고 바로 응답합니다. Event source mapping에서는 방향이 반대입니다. Lambda가 Amazon SQS나 Amazon Kinesis를 읽고, 모은 record를 함수에 보냅니다. 주황색을 보면 Lambda가 어디까지 맡는지 알 수 있습니다. Invoke API에서는 InvocationType으로 앞의 두 방식을 고르고, 요청 크기의 한도도 6 MB와 1 MB로 다릅니다.

[참고: 읽지 않음]
AWS Lambda API Reference, Invoke, 2027-01-01 확인
https://docs.aws.amazon.com/lambda/latest/api/API_Invoke.html
AWS Lambda Developer Guide, Invoking a Lambda Event Function asynchronously, 2027-01-01 확인
https://docs.aws.amazon.com/lambda/latest/dg/invocation-async.html
AWS Lambda Developer Guide, How Lambda processes records from stream and queue-based event sources, 2027-01-01 확인
https://docs.aws.amazon.com/lambda/latest/dg/invocation-eventsourcemapping.html
AWS Lambda Developer Guide, Lambda quotas, 2027-01-01 확인
https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html

---

# 03_사진_처리_경로

카메라가 찍은 사진을 Amazon S3에 저장하면 S3가 event를 보내고 Lambda 함수가 사진을 줄입니다. 결과는 다른 bucket에 저장하고 처리 기록은 Amazon DynamoDB에 남깁니다. 점선은 피해야 할 경로입니다. 결과를 원본 bucket에 저장하면 그 저장이 다시 event를 만들고 함수가 자신을 반복해서 호출합니다. 이 구성은 설명을 위한 예시입니다.

[참고: 읽지 않음]
AWS Lambda Developer Guide, Process Amazon S3 event notifications with Lambda, 2027-01-01 확인
https://docs.aws.amazon.com/lambda/latest/dg/with-s3.html
장면은 3D 렌더링이고, 구성은 설명을 위한 예시입니다.

---

# 04_비동기_호출의_재시도

가로 방향은 시간이고 간격은 실제 비율입니다. 첫 실행에서 오류가 나면 Lambda는 1분 뒤에 다시 실행하고, 또 오류가 나면 2분 뒤에 한 번 더 실행합니다. 그동안 event는 Lambda의 queue에 있고 호출한 쪽은 이미 202 응답을 받고 끝났습니다. 재시도 횟수는 MaximumRetryAttempts로 0에서 2까지, 보관 시간은 MaximumEventAgeInSeconds로 최대 6시간까지 정합니다. 세 번 모두 실패한 event는 on-failure destination이나 dead-letter queue를 설정해야 남습니다. 동시 실행이 부족해서 나는 429와 500번대 오류는 규칙이 다릅니다. 이때는 1초에서 시작해 최대 5분까지 간격을 늘리며, 기본값으로 최대 6시간 동안 다시 시도합니다.

[참고: 읽지 않음]
AWS Lambda Developer Guide, How Lambda handles errors and retries with asynchronous invocation, 2027-01-01 확인
https://docs.aws.amazon.com/lambda/latest/dg/invocation-async-error-handling.html
AWS Lambda Developer Guide, Configuring error handling settings for Lambda asynchronous invocations, 2027-01-01 확인
https://docs.aws.amazon.com/lambda/latest/dg/invocation-async-configuring.html
횟수와 간격은 기본값 기준입니다. 그림에서 함수의 실행 시간은 생략했습니다.

---

# 05_batch를_보내는_시점

왼쪽은 메시지가 네 개뿐이지만 batching window가 끝나서 보냅니다. 가운데는 메시지 열 개가 모여서 보냅니다. 오른쪽은 세 개뿐이지만 합계가 6 MB에 도달해서 보냅니다. Amazon SQS, Amazon Kinesis, Amazon DynamoDB는 batching window의 기본값이 0초라서, 설정하지 않으면 메시지가 있을 때 바로 보냅니다. SQS standard queue의 BatchSize는 기본값이 10이고 최대 10,000이며, 10보다 크게 정하려면 batching window도 1초 이상으로 정해야 합니다.

[참고: 읽지 않음]
AWS Lambda Developer Guide, How Lambda processes records from stream and queue-based event sources, 2027-01-01 확인
https://docs.aws.amazon.com/lambda/latest/dg/invocation-eventsourcemapping.html
AWS Lambda Developer Guide, Creating and configuring an Amazon SQS event source mapping, 2027-01-01 확인
https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html
메시지의 개수와 크기는 한도에 닿는 모습을 보이기 위한 그림입니다.

---

# 06_실행_환경_하나의_내용물

왼쪽의 칸 하나가 실행 환경 하나입니다. 기본 compute type에서는 여러 고객의 실행 환경이 같은 fleet에 있고, Firecracker MicroVM이 그 사이를 격리합니다. 오른쪽은 한 칸을 확대한 그림입니다. Runtime과 함수와 extension은 /tmp와 권한과 환경 변수를 함께 씁니다. 다음 호출이 같은 환경에서 실행되면 /tmp와 전역 변수의 내용이 그대로 있습니다.

[참고: 읽지 않음]
AWS Lambda Developer Guide, Understanding the Lambda execution environment lifecycle, 2027-01-01 확인
https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtime-environment.html
AWS Lambda Developer Guide, Lambda quotas, 2027-01-01 확인
https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html
기본 compute type 기준입니다. Lambda Managed Instances는 격리 방식이 다릅니다.
https://docs.aws.amazon.com/lambda/latest/dg/lambda-managed-instances.html

---

# 07_snapstart

위쪽에서는 환경 네 개가 각자 Init을 실행하고 그 뒤에 요청을 처리합니다. 아래쪽에서는 version을 publish할 때 Init을 한 번 실행하고 memory와 disk의 상태를 snapshot으로 저장합니다. 새 환경은 그 snapshot에서 시작하므로 호출이 들어온 뒤의 주황색 막대가 없습니다. 대신 Init에서 만든 ID가 모든 환경에 똑같이 복사됩니다. 고유 ID와 난수는 Python이면 register_after_restore로 등록한 함수나 handler 안에서 만듭니다. SnapStart는 ApplyOn을 PublishedVersions로 정하고 version을 publish해야 Lambda가 적용합니다.

[참고: 읽지 않음]
AWS Lambda Developer Guide, Improving startup performance with Lambda SnapStart, 2027-01-01 확인
https://docs.aws.amazon.com/lambda/latest/dg/snapstart.html
AWS Lambda Developer Guide, Activating and managing Lambda SnapStart, 2027-01-01 확인
https://docs.aws.amazon.com/lambda/latest/dg/snapstart-activate.html
AWS Lambda Developer Guide, Handling uniqueness with Lambda SnapStart, 2027-01-01 확인
https://docs.aws.amazon.com/lambda/latest/dg/snapstart-uniqueness.html
AWS Lambda Developer Guide, Lambda SnapStart runtime hooks for Python, 2027-01-01 확인
https://docs.aws.amazon.com/lambda/latest/dg/snapstart-runtime-hooks-python.html
막대의 길이는 개념을 보이기 위한 것이고 측정값이 아닙니다.

---

# 08_memory와_비용

가로는 memory, 세로는 실행 시간이고 면적이 비용입니다. AWS Compute Blog가 2021년 5월에 공개한 측정값이며, prime number를 계산하는 함수를 1,000회 호출한 평균입니다. 128 MB에서는 11.722초, 1,024 MB에서는 1.465초가 걸렸고 비용은 각각 0.024628달러와 0.024638달러입니다. 한 번 호출할 때의 사용량으로 보면 둘 다 1.47 GB-초입니다. CPU를 많이 쓰는 함수라서 나온 결과이므로, 자기 함수는 여러 memory 크기에서 직접 측정해야 합니다.

[참고: 읽지 않음]
AWS Compute Blog, Operating Lambda: Performance optimization – Part 2, 2021-05-04
https://aws.amazon.com/blogs/compute/operating-lambda-performance-optimization-part-2/
Prime number를 계산하는 함수의 평균 실행 시간과 1,000회 호출 비용(USD, 2021년 당시 가격)입니다.
AWS Lambda Developer Guide, Configure Lambda Event Function memory, 2027-01-01 확인
https://docs.aws.amazon.com/lambda/latest/dg/configuration-memory.html
