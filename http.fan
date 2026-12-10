# ---------- Start ----------
<start> ::= <get_head_request> | <post_form_request> | <post_multipart_request>

<get_head_request> ::= <method_nobody> " " <target> " " <version> <CRLF> <header>* <CRLF>

<post_form_request> ::= ("POST" " " <target> " " <version> <CRLF> <header>*
                        "Content-Type: application/x-www-form-urlencoded" <CRLF>
                        "Content-Length: " <form_length> <CRLF>
                        <CRLF>
                        <form_body>)

<post_multipart_request> ::= ("POST" " " <target> " " <version> <CRLF> <header>*
                             "Content-Type: multipart/form-data;boundary=" <boundary> <CRLF>
                             "Content-Length: " <multi_length> <CRLF>
                             <CRLF>
                             <multipart_body>)

# ---------- Request line ----------
<method_nobody> ::= "GET" | "HEAD"
<version> ::= "HTTP/1.0" | "HTTP/1.1"

<target> ::= <path> | <path> "?" <query>
<path> ::= "/" | ("/" <segment>)+
<segment> ::= <pchar>+
<query> ::= <param> | <param> "&" <query>
<param> ::= <pchar>+ "=" <pchar>*
<pchar> ::= <ALPHA> | <DIGIT> | "-" | "." | "_" | "~" | "+" | <pct>
<pct> ::= "%" <HEXDIG> <HEXDIG>

# ---------- Headers ----------
<header> ::= <content_length> | <content_type> | <content_disposition> | <random_header>

<content_length> ::= "Content-Length: " <DIGIT>+ <CRLF>
<content_type>::= "Content-Type: " <value> <CRLF>
<content_disposition> ::= "Content-Disposition: " <value> <CRLF>

<random_header> ::= <name> ": " <value> <CRLF>
<name>::= <ALPHA>+ ("-" <ALPHA>+)*
<value> ::= (<ALPHA> | <DIGIT> | "-" | "." | "/" | "=" | ";" | " ")+

# ---------- Bodies ----------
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
<payload> ::= (<ALPHA> | <DIGIT> | " " | "." | "-")*

# ---------- Core rules ----------
<CRLF> ::= "\r\n"
<ALPHA> ::= ("a" | "b" | "c" | "d" | "e" | "f" | "g" | "h" | "i" | "j" | "k" | "l" | "m"
           | "n" | "o" | "p" | "q" | "r" | "s" | "t" | "u" | "v" | "w" | "x" | "y" | "z"
           | "A" | "B" | "C" | "D" | "E" | "F" | "G" | "H" | "I" | "J" | "K" | "L" | "M"
           | "N" | "O" | "P" | "Q" | "R" | "S" | "T" | "U" | "V" | "W" | "X" | "Y" | "Z")
<DIGIT>  ::= "0" | "1" | "2" | "3" | "4" | "5" | "6" | "7" | "8" | "9"
<HEXDIG> ::= <DIGIT> | "A" | "B" | "C" | "D" | "E" | "F" | "a" | "b" | "c" | "d" | "e" | "f"

# ---------- Constraints ----------
# -- to improve performance claude recommended this
where forall <b> in <post_multipart_request>..<boundary>:
          str(<b>) == str(<post_multipart_request>.<boundary>)