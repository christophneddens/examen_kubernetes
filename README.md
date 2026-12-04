# Kubernetes exam: User API with a MySQL database

A FastAPI API (`files/main.py`) reads users from a MySQL database. Both run on Kubernetes:

- **Deployment** `my-deployment-eval`: 3 Pods. Each Pod holds 2 containers:
  - `mysql`: the database (`datascientest/mysql-k8s:1.0.0`, database `Main`, table `Users`)
  - `api`: the API (`christophneddens/my-api-eval:1.0.0` on Docker Hub, built from the `Dockerfile`)
- **Secret** `my-secret-eval`: the database password, so that it is not written in the code
- **Service** `my-service-eval` (ClusterIP): one fixed address for the 3 Pods, port 8001 to 8000
- **Ingress** `my-ingress-eval`: lets requests from outside the cluster reach the Service

Path of a request:

```
outside -> Ingress (port 80) -> Service my-service-eval (port 8001)
        -> one of the 3 Pods: container api (port 8000) -> container mysql (127.0.0.1:3306)
```

## Files

| File | Content |
|---|---|
| `files/main.py` | the reworked API (changes below) |
| `files/requirements.txt` | Python libraries; SQLAlchemy pinned to 1.4.54 |
| `Dockerfile` | unchanged from the exam |
| `my-secret-eval.yml` | Secret with the password (key `password`, base64) |
| `my-deployment-eval.yml` | Deployment: 3 Pods, 2 containers each |
| `my-service-eval.yml` | Service of type ClusterIP |
| `my-ingress-eval.yml` | Ingress (default backend = the Service) |

The yml files are commented line by line.

## Changes to the given code

1. `import os`, to read environment variables.
2. `mysql_url = '127.0.0.1:3306'`: the two containers of a Pod share one IP address, so the API reaches MySQL through localhost. It is written as 127.0.0.1 because the MySQL client treats the name `localhost` as "use a local socket file", and that file only exists inside the MySQL container.
3. `mysql_password = os.environ.get('MYSQL_ROOT_PASSWORD')`: the password (`datascientest1234`) is not hard-coded. Kubernetes puts it into the environment variable `MYSQL_ROOT_PASSWORD` from the Secret `my-secret-eval` (`secretKeyRef`). Both containers get it from the same Secret. The Secret stores the value base64-encoded, which is an encoding, not encryption.
4. Two missing closing quotes fixed: `'root'` and `'daniel'`.
5. `requirements.txt`: `sqlalchemy==1.4.54`. The code passes plain SQL strings to `connection.execute()`, which SQLAlchemy 2.x no longer accepts (`ObjectNotExecutableError`, error 500 on `/users`).

## Build and push the image

```bash
docker build -t christophneddens/my-api-eval:1.0.0 .
docker push christophneddens/my-api-eval:1.0.0
```

## Deploy

The Secret comes first, because the containers need it to start.

```bash
kubectl apply -f my-secret-eval.yml
kubectl apply -f my-deployment-eval.yml
kubectl apply -f my-service-eval.yml
kubectl apply -f my-ingress-eval.yml
```

## Test

```bash
kubectl get pods                   # 3 Pods, READY 2/2, STATUS Running
kubectl get ingress                # the Ingress my-ingress-eval, port 80
curl http://<ADDRESS>/status       # 1
curl http://<ADDRESS>/users        # list of the 100 users
curl http://<ADDRESS>/users/1      # {"user_id":1,"username":"August",...}
curl http://<ADDRESS>/users/101    # {"detail":"Unknown User ID"}
```

`<ADDRESS>` is the address of the Ingress. On the k3s VM used for this exam, the ADDRESS column of `kubectl get ingress` stayed empty, but the Ingress works: Traefik, the Ingress controller of k3s, answers on port 80 of the node, so `<ADDRESS>` is the node's IP address (here 172.31.37.47).

In the browser, through an SSH tunnel to that address:

```bash
ssh -i <key.pem> -L 8000:<ADDRESS>:80 ubuntu@<VM address>
```

then open `http://localhost:8000/docs`.

Tested on 3 and 4 December 2026 on k3s v1.33.3 (Ingress controller: Traefik), also after a restart of the VM.
