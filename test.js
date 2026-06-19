fetch("https://mcp.swiggy.com/food/sse").then(r => console.log(r.status));
fetch("https://mcp.swiggy.com/food/sse", { method: "POST" }).then(r => console.log(r.status));
