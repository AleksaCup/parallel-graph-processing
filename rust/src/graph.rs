use std::collections::HashMap;

#[derive(Debug)]
pub struct Graph {
    pub adj: HashMap<usize, Vec<usize>>,
}

impl Graph {
    pub fn new() -> Self {
        Graph {
            adj: HashMap::new(),
        }
    }

    pub fn add_edge(&mut self, u: usize, v: usize) {
        self.adj.entry(u).or_insert(Vec::new()).push(v);
        self.adj.entry(v).or_insert(Vec::new()).push(u);
    }

    pub fn neighbors(&self, u: usize) -> &[usize] {
        self.adj.get(&u).map(|v| v.as_slice()).unwrap_or(&[])
    }

    pub fn nodes(&self) -> Vec<usize> {
        self.adj.keys().cloned().collect()
    }
}
