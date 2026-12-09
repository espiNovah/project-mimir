<div class="lesson-note" markdown="1">

#### This lesson is optional

You can skip this lesson. No later lesson or project depends on it. Read it if job postings you care about list Kubernetes or Terraform, which many do, usually as a nice-to-have. Everything here runs free on your laptop, except one `terraform plan` against the Google Cloud project you already have.

</div>

### Introduction

Cloud Run hid two big pieces of machinery from you. The first is a **container orchestrator**: the system that decides where containers run, restarts them when they crash, and swaps old versions for new ones. The industry standard is **Kubernetes** (often shortened to "K8s"). The second is the setup itself. You created your service account, secrets and service by typing `gcloud` commands. Real teams describe that setup in files and let a tool create it, which is called **infrastructure as code (IaC)**. The standard tool there is **Terraform**.

The goal of this lesson is narrow, and it's worth saying plainly. You won't learn to operate a Kubernetes cluster or design a company's cloud setup. Those are full-time jobs for platform engineers. You'll learn enough to **read** the files an AI team keeps next to its code, **run** them, and **make small changes** in a pull request without breaking anything. You'll run the Docker image you already have on a local Kubernetes cluster, then describe your Cloud Run setup from One Real Cloud in Terraform.

### Lesson overview

This section contains a general overview of topics that you will learn in this lesson.

- What Kubernetes does: clusters, nodes, pods and desired state.
- Running your API on a free local cluster with `kind`.
- Deployments, Services, ConfigMaps, Secrets and health probes.
- Rolling out, debugging and rolling back with `kubectl`.
- How Cloud Run's ideas map onto Kubernetes, plus Helm, managed clusters and GPUs.
- Terraform's providers, resources, state, variables and outputs, and the plan, apply and destroy cycle.
- How to talk honestly about both tools in an interview.

### Kubernetes in one picture

A Kubernetes **cluster** is a group of machines, called **nodes**, managed as one. A **control plane** (a set of programs, usually run by your cloud provider) decides what runs where. You never tell Kubernetes "start a container on node 3." You tell it the **desired state**, such as "two copies of this image should always be running," and its controllers work nonstop to make reality match. If a container crashes, it gets restarted. If a node dies, its containers are recreated elsewhere. Cloud Run does the same thing behind the scenes, and in fact Cloud Run implements the API of Knative, an open-source layer that runs on Kubernetes.

The smallest thing Kubernetes runs is a **pod**: one or more containers that share a network address. You almost never create pods directly. You write YAML files describing higher-level **objects**, and you send them to the cluster with `kubectl`, the command-line tool for Kubernetes. Four kinds of object cover a typical API:

- A **Deployment** keeps a set number of identical pods running from one image, and replaces them gradually when the image changes.
- A **Service** gives those pods one stable name and address inside the cluster, and spreads requests across them. Pods come and go, but the Service stays.
- A **ConfigMap** holds plain configuration as key-value pairs.
- A **Secret** holds sensitive values. It's the cluster's built-in place for secrets, but it isn't a safe by default: values are only base64-encoded, not encrypted, so anyone allowed to read Secrets can read them. Real clusters lock that down or sync values from a manager such as Google's Secret Manager.

### A cluster on your laptop

**kind** ("Kubernetes in Docker") runs a whole cluster inside Docker containers on your machine. It's free and needs no account, and it's what Kubernetes' own developers use for testing. Install it and `kubectl` (on a Mac, `brew install kind kubectl`; other systems are covered in the kind quick start), make sure Docker is running, then:

```bash
kind create cluster --name mimir          # about a minute; kubectl is now pointed at it
kubectl get nodes                         # one node, STATUS Ready

# Build your API image from Docker and Docker Compose, with a real version tag.
docker build -t mimir-api:v1 .
# kind's node can't see your laptop's images, so copy the image in.
kind load docker-image mimir-api:v1 --name mimir
```

Use a version tag like `v1` rather than `latest`. With `latest`, Kubernetes always tries to pull from a registry, fails to find your local image, and the pod never starts.

Kubernetes checks health with two kinds of **probe**. A **readiness probe** asks "should this pod get traffic right now?" A failing pod is taken out of the Service but left running. A **liveness probe** asks "is this process stuck?" A failing pod is restarted. They should check different things. Your `/health` route checks the database, which is right for readiness. If liveness checked the database, though, a database outage would make Kubernetes restart every pod over and over, which fixes nothing. Add a route that only proves the process answers:

```python
# main.py: next to /health
@app.get("/live")
def live():
    return {"status": "ok"}   # no database call: "is the process alive?" and nothing more
```

Rebuild and load the image after that change. Then create the Secret from your shell. Like Secret Manager, this keeps values out of any file. Use a staging or throwaway database URL, never production's:

```bash
kubectl create secret generic mimir-secrets \
  --from-literal=ANTHROPIC_API_KEY="$ANTHROPIC_API_KEY" \
  --from-literal=DATABASE_URL="$DATABASE_URL" \
  --from-literal=AUTH_SECRET="$(openssl rand -hex 32)"
```

### Your app as Kubernetes objects

Put the rest in one file, `k8s/app.yaml`. The `---` lines separate objects:

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: mimir-config
data:                          # the same plain settings as deploy/staging.yaml
  APP_ENV: "staging"
  LOG_LEVEL: "INFO"
  INLINE_JOBS: "true"
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: mimir-api
spec:
  replicas: 2                  # desired state: always two pods
  selector:
    matchLabels: {app: mimir-api}
  template:                    # the pod to stamp out
    metadata:
      labels: {app: mimir-api}
    spec:
      containers:
        - name: api
          image: mimir-api:v1
          ports: [{containerPort: 8000}]
          envFrom:             # every key becomes an environment variable
            - configMapRef: {name: mimir-config}
            - secretRef: {name: mimir-secrets}
          env:
            - {name: APP_VERSION, value: "v1"}
          resources:
            requests: {cpu: 100m, memory: 256Mi}   # what the scheduler reserves
            limits: {memory: 512Mi}                # killed if it uses more
          readinessProbe:
            httpGet: {path: /health, port: 8000}
            periodSeconds: 5
          livenessProbe:
            httpGet: {path: /live, port: 8000}
            initialDelaySeconds: 10
            periodSeconds: 10
---
apiVersion: v1
kind: Service
metadata:
  name: mimir-api
spec:
  selector: {app: mimir-api}   # send traffic to pods with this label
  ports: [{port: 80, targetPort: 8000}]
```

Labels are the glue. The Deployment stamps `app: mimir-api` onto every pod it creates, and the Service finds its pods by that same label. `100m` CPU means a tenth of a core, and `256Mi` is 256 mebibytes.

### Running and debugging it

```bash
kubectl apply -f k8s/app.yaml            # send the desired state; safe to run again after edits
kubectl get pods                          # wait for 2/2 pods with READY 1/1
kubectl logs deployment/mimir-api         # your app's stdout, from one of the pods
kubectl port-forward service/mimir-api 8080:80    # in a second terminal
curl localhost:8080/health                # then: uv run python smoke.py http://localhost:8080
```

When something is wrong, `kubectl describe pod <name>` is the first command to run. Its **Events** section at the bottom tells you, in plain words, why a pod isn't running. You'll see image pull failures, failed probes, missing Secrets, and pods killed for using too much memory. Here are the statuses you'll meet most:

- `ImagePullBackOff`: the image name or tag is wrong, or you forgot `kind load`.
- `CrashLoopBackOff`: the container starts and exits. Read `kubectl logs <pod> --previous` for the crash.
- Running, but READY `0/1`: the readiness probe fails. Usually the database URL is the problem.

### Rollouts and rollbacks

Change the image and Kubernetes performs a **rolling update**. It starts a new pod, waits until it's ready, and only then removes an old one. Users never see a gap. Try a good release, then a bad one:

```bash
docker build -t mimir-api:v2 . && kind load docker-image mimir-api:v2 --name mimir
kubectl set image deployment/mimir-api api=mimir-api:v2   # or edit the YAML and apply it
kubectl rollout status deployment/mimir-api               # waits until the rollout finishes

kubectl set image deployment/mimir-api api=mimir-api:v3   # a tag that doesn't exist
kubectl get pods                         # one new pod stuck in ImagePullBackOff; the old two still serve
kubectl rollout undo deployment/mimir-api                 # back to v2
kubectl rollout history deployment/mimir-api
```

The bad release never took traffic, because the new pod never became ready and the old pods weren't removed. That's the same safety net Cloud Run gave you with revisions, and it's why readiness probes matter.

### Cloud Run ideas in Kubernetes

Everything you learned in One Real Cloud and Environments and Releases has a Kubernetes name:

| On Cloud Run | In Kubernetes |
| --- | --- |
| A service | A Deployment plus a Service |
| A revision | A ReplicaSet: each rollout creates one, which is what `rollout undo` returns to |
| `--set-env-vars`, `deploy/staging.yaml` | A ConfigMap |
| `--set-secrets` from Secret Manager | A Secret, often synced from a secret manager |
| `--max-instances`, autoscaling | `replicas`, or a HorizontalPodAutoscaler that changes it |
| The runtime service account | A ServiceAccount, linked to a cloud identity on GKE, EKS and AKS |
| Startup and liveness probes | The same probes; Cloud Run borrowed them from Kubernetes |
| A Cloud Run job for migrations | A Job that runs `alembic upgrade head` once |
| Traffic splits and tagged URLs | Not built in: an Ingress or Gateway, or a tool such as Argo Rollouts |
| Scale to zero | Not by default: pods run, and nodes cost money, even with no traffic |

That last row is the main reason a small team picks Cloud Run. A cluster costs money when idle, and somebody has to upgrade it.

### Helm, managed clusters and GPUs

Three things you'll see next to Kubernetes at work:

- **Helm** packages Kubernetes YAML as a **chart**: templates plus a `values.yaml` file of settings. Teams install databases, monitoring tools and model servers from shared charts with `helm install`. Most of your changes will be edits to a `values.yaml`, such as an image tag, a replica count or an environment variable.
- **Managed clusters.** At work the cluster is **GKE** (Google), **EKS** (AWS) or **AKS** (Azure). The provider runs the control plane, and your `kubectl` commands and YAML are exactly the same as on kind. Their prices vary, but nodes always bill while they run. Don't create one just to practice, because kind teaches the same commands for free.
- **GPU nodes for model serving.** When a team serves open-weight models itself, it adds a pool of GPU nodes and asks for a GPU in the pod's `resources` (`nvidia.com/gpu: 1`), usually running vLLM. That's how "AI platform" teams use Kubernetes. The ML elective's [Serving Open Models](#/lessons/ml/serving-open-models) covers vLLM itself.

When you're done, `kind delete cluster --name mimir` removes everything.

### Terraform in one picture

Your `gcloud` commands from One Real Cloud were **imperative**: "create this account, now grant this role." If you lose track of what you ran, nobody can rebuild the setup exactly. Terraform is **declarative**, like Kubernetes. You describe what should exist in `.tf` files written in HCL, Terraform's configuration language, and Terraform works out the steps. Five ideas cover most of it:

- A **provider** is a plugin that talks to one platform's API. `hashicorp/google` knows Google Cloud, and there are providers for AWS, Azure, Cloudflare, GitHub and hundreds more.
- A **resource** is one thing that should exist, such as a service account, a secret or a Cloud Run service. It has a type and a local name, for example `google_cloud_run_v2_service.api`.
- **Variables** are inputs, such as the project ID, and **outputs** are values printed after a run, such as the service URL.
- **State** is Terraform's record of which real object belongs to which resource, kept in a file called `terraform.tfstate`.
- **The cycle.** `terraform plan` compares your files with the state and the real cloud, and prints what it *would* change. `terraform apply` makes those changes after you confirm. `terraform destroy` deletes everything the state tracks.

Read every plan before you apply it. Each line starts with a symbol. `+` creates, `~` updates in place, `-` destroys, and `-/+` destroys and recreates. A surprise `-` on a database is how outages begin.

Terraform changed its license in 2023, and the community forked it as **OpenTofu**, run by the Linux Foundation. OpenTofu's `tofu` command takes the same files and subcommands, so everything below works with either.

### Describing your Cloud Run service

Install Terraform (`brew install hashicorp/tap/terraform` on a Mac, or OpenTofu with `brew install opentofu`). Terraform uses your Application Default Credentials (`gcloud auth application-default login`). Then write the core of One Real Cloud in `infra/main.tf`:

```hcl
terraform {
  required_providers {
    google = { source = "hashicorp/google", version = "~> 8.0" }
  }
}

variable "project_id" { type = string }
variable "region" {
  type    = string
  default = "us-central1"
}
variable "image" { type = string } # the image your service runs now

provider "google" {
  project = var.project_id
  region  = var.region
}

resource "google_service_account" "api" {
  account_id   = "mimir-api"
  display_name = "Mimir API runtime"
}

# The secret's container only. Its value stays out of Terraform (see State files).
resource "google_secret_manager_secret" "anthropic" {
  secret_id = "anthropic-api-key"
  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_iam_member" "api_reads_anthropic" {
  secret_id = google_secret_manager_secret.anthropic.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.api.email}"
}

resource "google_cloud_run_v2_service" "api" {
  name                = "mimir-api"
  location            = var.region
  deletion_protection = false # lets terraform destroy remove it

  template {
    service_account = google_service_account.api.email
    scaling {
      max_instance_count = 1
    }
    containers {
      image = var.image
      ports {
        container_port = 8000
      }
      env {
        name  = "LOG_LEVEL"
        value = "INFO"
      }
      env {
        name = "ANTHROPIC_API_KEY"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.anthropic.secret_id
            version = "1"
          }
        }
      }
    }
  }
}

resource "google_cloud_run_v2_service_iam_member" "public" {
  name     = google_cloud_run_v2_service.api.name
  location = var.region
  role     = "roles/run.invoker"
  member   = "allUsers" # the same as --allow-unauthenticated
}

output "url" { value = google_cloud_run_v2_service.api.uri }
```

Notice the references. Instead of copying the service account's email, the service points at `google_service_account.api.email`. Terraform reads those references to work out the order: account first, then the secret binding and the service. If you followed Environments and Releases, change the names to match yours, such as `mimir-api-staging` and `mimir-staging`.

### Importing what already exists

If your service from One Real Cloud still exists, a plain `terraform apply` would try to create it again and fail, because the name is taken. **Importing** tells Terraform "this resource in my file is that object in the cloud." Add `infra/imports.tf`:

```hcl
import {
  to = google_service_account.api
  id = "projects/${var.project_id}/serviceAccounts/mimir-api@${var.project_id}.iam.gserviceaccount.com"
}
import {
  to = google_secret_manager_secret.anthropic
  id = "projects/${var.project_id}/secrets/anthropic-api-key"
}
import {
  to = google_cloud_run_v2_service.api
  id = "projects/${var.project_id}/locations/${var.region}/services/mimir-api"
}
```

```bash
cd infra
terraform init                       # downloads the provider, creates .terraform.lock.hcl
IMAGE=$(gcloud run services describe mimir-api --region us-central1 \
  --format 'value(spec.template.spec.containers[0].image)')
terraform plan -var "project_id=$(gcloud config get-value project)" -var "image=$IMAGE"
```

The first plan is the lesson. It will show the imports, and probably some `~` updates. Your file doesn't mention the other two secrets, the `--port` you set, or the extra environment variables, so Terraform proposes to *remove* them. That gap between the files and reality is called **drift**. Edit `main.tf` until the plan shows only imports and no changes, and then `terraform apply` simply records the imports in state. The IAM bindings may show as creates, which is harmless: adding a binding that already exists changes nothing. (The older `terraform import` command does the same job one resource at a time.)

If you already ran `teardown.sh`, recreate instead. Delete `imports.tf`, since there's nothing to import. Run `terraform apply -target=google_secret_manager_secret.anthropic`, add the value with `printf '%s' "$ANTHROPIC_API_KEY" | gcloud secrets versions add anthropic-api-key --data-file=-`, and then run a full `terraform apply`. The service can't start until version 1 of its secret exists. Finish with `terraform destroy`, and check that the plan lists only what you expect.

### State files

The state file is a JSON snapshot of every resource's attributes. That's why it must never go in Git:

- **It holds secrets.** Had you used `google_secret_manager_secret_version` with the key in `secret_data`, the key would sit in `terraform.tfstate` in plain text. That's why the value stays out of Terraform here. Even without that, state is full of details an attacker would like.
- **It must be shared and locked.** If two people apply from two copies of the state, each believes it owns the infrastructure, and they undo each other's changes. Teams keep state in a **remote backend**, such as a Cloud Storage bucket, an S3 bucket or Terraform Cloud, which also *locks* the state so only one apply runs at a time.

Add this to your `.gitignore`. Do commit `.terraform.lock.hcl`, which pins provider versions the way `uv.lock` pins packages:

```text
.terraform/
*.tfstate
*.tfstate.*
*.tfvars
```

### When these show up at work

In AI engineer postings, Kubernetes and Terraform are usually nice-to-haves. They're must-haves for platform, MLOps and infrastructure roles, and at large companies where every service runs on a shared cluster. Your first contact will rarely be building anything. It'll be a pull request that bumps an image tag in a Helm `values.yaml`, adds an environment variable to a Deployment, or adds a secret to a Terraform module, reviewed by a platform team. Being able to read the plan or the YAML diff, and to explain what changes, is the actual skill.

In an interview, say exactly what you've done: "I've run my containerized FastAPI service on a local kind cluster with a Deployment, Service, ConfigMap, Secret and probes. I've debugged it with describe and logs, and practiced rollouts and rollbacks. I've described my Cloud Run setup in Terraform, imported the existing resources and fixed the drift. I haven't operated a production cluster." That answer is believable, and it invites good follow-up questions. Claiming production Kubernetes experience you don't have falls apart at the first question about node pools or upgrades.

### Assignment

<div class="lesson-content__panel" markdown="1">

1. Work through the [kind quick start](https://kind.sigs.k8s.io/docs/user/quick-start/), the reference for creating clusters and loading images.
   - Read "Installation", "Creating a Cluster" and "Loading an Image Into Your Cluster".
1. Read [Configure liveness, readiness and startup probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/) from the Kubernetes docs, to see every probe option and when to use each one.
1. Read the Kubernetes [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) concept page, especially "Updating a Deployment" and "Rolling Back a Deployment", and keep the [kubectl quick reference](https://kubernetes.io/docs/reference/kubectl/quick-reference/) open while you practice.
1. Do HashiCorp's free [Get started with Google Cloud](https://developer.hashicorp.com/terraform/tutorials/gcp-get-started) tutorials, then read the [state documentation](https://developer.hashicorp.com/terraform/language/state) and the [import block](https://developer.hashicorp.com/terraform/language/import) page.
   - Skip anything that creates a virtual machine, or delete it the same day.
1. Practice: run your API on kind.
   - Add `/live`, write `k8s/app.yaml`, and get two ready pods passing `smoke.py` through `port-forward`.
   - Break it three ways (a wrong image tag, a wrong `DATABASE_URL` in the Secret, a liveness probe on a path that doesn't exist), and write down what `get pods` and `describe` showed for each.
   - Roll out a `v2`, then roll it back with `rollout undo`. Save the commands and output in a `K8S.md`.
1. Practice: put One Real Cloud in Terraform.
   - Write `infra/main.tf`, including the other two secrets, and import your existing resources, or recreate them if you tore them down.
   - Edit until `terraform plan` reports no changes, and save that output in your README.
   - Run `terraform destroy` when you're done, and confirm that no state file is tracked by Git.

</div>

### Knowledge check

The following questions are an opportunity to reflect on key topics in this lesson. If you can't answer a question, click on it to review the material, but keep in mind you are not expected to memorize or master this knowledge.

- [What does it mean that Kubernetes works from desired state, and what do a Deployment and a Service each do?](#kubernetes-in-one-picture)
- [Why should a liveness probe not check the database, when a readiness probe may?](#a-cluster-on-your-laptop)
- [What does the Events section of kubectl describe tell you, and what does CrashLoopBackOff mean?](#running-and-debugging-it)
- [Why did the bad v3 release never receive traffic?](#rollouts-and-rollbacks)
- [Which Kubernetes objects match a Cloud Run revision, env vars, secrets and a migration job, and what is missing?](#cloud-run-ideas-in-kubernetes)
- [What do terraform plan, apply and destroy do, and what does a -/+ line in a plan mean?](#terraform-in-one-picture)
- [Why does the state file never go in Git, and why did this lesson keep the secret's value out of Terraform?](#state-files)

### Additional resources

This section contains helpful links to related content. It isn't required, so consider it supplemental.

- [Kubernetes Basics](https://kubernetes.io/docs/tutorials/kubernetes-basics/) is the official interactive tutorial, covering the same objects from a different angle.
- [Helm's quickstart guide](https://helm.sh/docs/intro/quickstart/) shows how to install a chart and override its values.
- [The google_cloud_run_v2_service resource](https://registry.terraform.io/providers/hashicorp/google/latest/docs/resources/cloud_run_v2_service) lists every setting, including probes, Cloud SQL connections and traffic splits.
- [Store Terraform state in a Cloud Storage bucket](https://cloud.google.com/docs/terraform/resource-management/store-state) walks through setting up a remote backend on Google Cloud.
- [The OpenTofu documentation](https://opentofu.org/docs/intro/) explains the fork and its differences from Terraform.
