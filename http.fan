# --- Start ---
<start> ::= <get_head_request> | <post_form_request> | <post_multipart_request>

<get_head_request> ::= <method_nobody> " " <target> " " <version> <CRLF> <header>* <CRLF>

<post_form_request> ::= ("POST" " " <target> " " <version> <CRLF> <plain_header>*
                        "Content-Type: application/x-www-form-urlencoded" <CRLF>
                        "Content-Length: " <form_length> <CRLF>
                        <CRLF>
                        <form_body>)

<post_multipart_request> ::= ("POST" " " <target> " " <version> <CRLF> <plain_header>*
                             "Content-Type: multipart/form-data;boundary=" <boundary> <CRLF>
                             "Content-Length: " <multi_length> <CRLF>
                             <CRLF>
                             <multipart_body>)

# --- Request line ---
<method_nobody> ::= "GET" | "HEAD"
<version> ::= "HTTP/1.0" | "HTTP/1.1"

<target> ::= <path> | <path> "?" <query>
<path> ::= "/" | ("/" <segment>)+
<segment> ::= <pchar>* | "." | ".."
<query> ::= <param> | <param> "&" <query>
<param> ::= <pchar>+ "=" <pchar>*
<pchar> ::= <ALPHA> | <DIGIT> | "-" | "." | "_" | "~" | "+" | <pct>
<pct> ::= "%" <HEXDIG> <HEXDIG> | "%" <HEXDIG> | "%" | "%" <ALPHA> <ALPHA> | "%00" | "%2F" | "%25"

# --- Headers ---
<plain_header> ::= <random_header>
<header> ::= <content_length> | <content_type> | <content_disposition> | <random_header>

<content_length> ::= "Content-Length: " <DIGIT>+ <CRLF>
<content_type>::= "Content-Type: " <value> <CRLF>
<content_disposition> ::= "Content-Disposition: " <value> <CRLF>

<random_header> ::= <name> ": " <value> <CRLF>
<name>::= <ALPHA>+ ("-" <ALPHA>+)*
<value> ::= (<ALPHA> | <DIGIT> | "-" | "." | "/" | "=" | ";" | " ")+

# --- Bodies ---
# -- to improve performance claude recommended this to not repeat the operation until a match and reuse the existing ones.
<form_length> ::= <DIGIT>+ := str(len(str(<form_body>)))
<multi_length> ::= <DIGIT>+ := str(len(str(<multipart_body>)))

<form_body> ::= <form_pair> ("&" <form_pair>)*
<form_pair> ::= <pchar>+ "=" <pchar>*

<boundary> ::= (<ALPHA> | <DIGIT>)+
<multipart_body> ::= <part>+ "--" <boundary> "--" <CRLF>
<part> ::= "--" <boundary> <CRLF> <part_headers> <CRLF> <payload> <CRLF>
<part_headers> ::= <disposition> <CRLF> | <disposition> <CRLF> "Content-Type: text/plain" <CRLF>
<disposition> ::= "Content-Disposition: form-data; name=\"" <ident> "\"" | "Content-Disposition: form-data; name=\"" <ident> "\"; filename=\"" <ident> "\""
<ident> ::= (<ALPHA> | <DIGIT> | "_")+
<payload> ::= (<ALPHA> | <DIGIT> | " " | "." | "-")* | <boundary_in_payload>
<boundary_in_payload> ::= <CRLF> "--" <boundary> (<CRLF> | "--" | <ALPHA>)

# --- Core rules ---
<CRLF> ::= "\r\n"
<ALPHA> ::= r"[a-zA-Z]"
<DIGIT>  ::= r"[0-9]"
<HEXDIG> ::= r"[0-9a-fA-F]"

# --- Constraints ---
# -- to improve performance claude recommended this
where forall <b> in <post_multipart_request>..<boundary>:
          str(<b>) == str(<post_multipart_request>.<boundary>)

# -- rfc limit
where len(str(<post_multipart_request>.<boundary>)) <= 70

# -- realistic servers most limit at 8KB
where len(str(<start>)) <= 8192