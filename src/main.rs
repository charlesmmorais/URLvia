use clap::Parser;
use reqwest::{
    Certificate, Method, Url,
    blocking::{Client, Response},
    header::{CONTENT_TYPE, HeaderMap, HeaderName, HeaderValue},
    redirect::Policy,
};
use std::{
    fs,
    io::{self, Read, Write},
    path::PathBuf,
    process::ExitCode,
};

#[derive(Parser)]
#[command(version, about = "Cliente HTTP(S) em Rust")]
struct Args {
    /// Endereço HTTP ou HTTPS
    url: String,
    #[arg(short = 'X', long = "request")]
    method: Option<String>,
    /// Envia HEAD e exibe os cabeçalhos
    #[arg(short = 'I', long = "head", conflicts_with = "data")]
    head: bool,
    /// Segue até dez redirecionamentos
    #[arg(short = 'L', long = "location")]
    location: bool,
    /// Cabeçalho no formato Nome: valor
    #[arg(short = 'H', long = "header")]
    headers: Vec<String>,
    /// Dados de formulário, @arquivo ou @- para stdin
    #[arg(short = 'd', long = "data", allow_hyphen_values = true)]
    data: Vec<String>,
    /// Grava a resposta no arquivo (- usa stdout)
    #[arg(short = 'o', long = "output")]
    output: Option<PathBuf>,
    /// Retorna código 22 para HTTP 400 ou superior
    #[arg(short = 'f', long = "fail")]
    fail: bool,
    /// Suprime mensagens de erro
    #[arg(short = 's', long = "silent")]
    silent: bool,
    /// Exibe erros mesmo com -s
    #[arg(short = 'S', long = "show-error")]
    show_error: bool,
    /// Certificados PEM adicionais para validar o servidor
    #[arg(long)]
    cacert: Option<PathBuf>,
}

struct Failure(u8, String);
type Result<T> = std::result::Result<T, Failure>;

fn failure(code: u8, error: impl std::fmt::Display) -> Failure {
    Failure(code, error.to_string())
}

fn form_data(parts: &[String]) -> Result<Vec<u8>> {
    let mut body = Vec::new();
    for (i, part) in parts.iter().enumerate() {
        if i > 0 {
            body.push(b'&');
        }
        if let Some(path) = part.strip_prefix('@') {
            let bytes = if path == "-" {
                let mut data = Vec::new();
                io::stdin()
                    .read_to_end(&mut data)
                    .map_err(|e| failure(26, e))?;
                data
            } else {
                fs::read(path).map_err(|e| failure(26, e))?
            };
            body.extend(
                bytes
                    .into_iter()
                    .filter(|b| !matches!(b, b'\r' | b'\n' | 0)),
            );
        } else {
            body.extend_from_slice(part.as_bytes());
        }
    }
    Ok(body)
}

fn write_response(mut response: Response, head: bool, output: &mut dyn Write) -> io::Result<()> {
    if head {
        writeln!(
            output,
            "{:?} {} {}\r",
            response.version(),
            response.status().as_u16(),
            response.status().canonical_reason().unwrap_or("")
        )?;
        for (name, value) in response.headers() {
            write!(output, "{name}: ")?;
            output.write_all(value.as_bytes())?;
            output.write_all(b"\r\n")?;
        }
        output.write_all(b"\r\n")?;
    } else {
        io::copy(&mut response, output)?;
    }
    output.flush()
}

fn run(args: &Args) -> Result<()> {
    let url = Url::parse(&args.url).map_err(|e| failure(3, e))?;
    if !matches!(url.scheme(), "http" | "https") {
        return Err(failure(1, "protocolo fora do perfil HTTP(S)"));
    }
    let mut client = Client::builder()
        .user_agent(concat!("urlvia/", env!("CARGO_PKG_VERSION")))
        .redirect(if args.location {
            Policy::limited(10)
        } else {
            Policy::none()
        });
    if let Some(path) = &args.cacert {
        let pem = fs::read(path).map_err(|e| failure(77, e))?;
        let certs = Certificate::from_pem_bundle(&pem).map_err(|e| failure(77, e))?;
        if certs.is_empty() {
            return Err(failure(77, "arquivo PEM sem certificados"));
        }
        for cert in certs {
            client = client.add_root_certificate(cert);
        }
    }
    let method = match args.method.as_ref() {
        Some(value) => Method::from_bytes(value.as_bytes()).map_err(|e| failure(2, e))?,
        None if args.head => Method::HEAD,
        None if !args.data.is_empty() => Method::POST,
        None => Method::GET,
    };
    let mut headers = HeaderMap::new();
    for raw in &args.headers {
        let (name, value) = raw
            .split_once(':')
            .ok_or_else(|| failure(2, "use -H 'Nome: valor'"))?;
        let name = HeaderName::from_bytes(name.as_bytes()).map_err(|e| failure(2, e))?;
        let value = HeaderValue::from_str(value.trim()).map_err(|e| failure(2, e))?;
        headers.append(name, value);
    }
    let client = client.build().map_err(|e| failure(2, e))?;
    let mut request = client.request(method, url);
    if !args.data.is_empty() {
        headers
            .entry(CONTENT_TYPE)
            .or_insert(HeaderValue::from_static(
                "application/x-www-form-urlencoded",
            ));
        request = request.body(form_data(&args.data)?);
    }
    let response = request.headers(headers).send().map_err(|e| {
        let code = if e.is_timeout() {
            28
        } else if e.is_redirect() {
            47
        } else {
            1
        };
        failure(code, e.without_url())
    })?;
    if args.fail && response.status().as_u16() >= 400 {
        return Err(failure(22, response.status()));
    }
    let mut output: Box<dyn Write> = match &args.output {
        Some(path) if path.as_os_str() != "-" => {
            Box::new(fs::File::create(path).map_err(|e| failure(23, e))?)
        }
        _ => Box::new(io::stdout().lock()),
    };
    write_response(response, args.head, &mut output).map_err(|e| failure(23, e))
}

fn main() -> ExitCode {
    let args = Args::parse();
    match run(&args) {
        Ok(()) => ExitCode::SUCCESS,
        Err(Failure(code, message)) => {
            if !args.silent || args.show_error {
                eprintln!("urlvia: ({code}) {message}");
            }
            ExitCode::from(code)
        }
    }
}
